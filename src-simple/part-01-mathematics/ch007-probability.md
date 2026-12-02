---
id: math-probability
number: 7
part: I
tier: focused
status: reviewed
requires: [math-notation, math-functions]
provides: [probability-term, sample-space, conditional-probability,
           statistical-independence, bayes-theorem, prior-term, posterior,
           likelihood-term]
citations: [deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the three axioms (basic rules) of probability. Derive simple results
   from them.
2. Write down the sample space of a problem. Explain why getting it wrong is
   the most common cause of probability mistakes.
3. Compute conditional probabilities. Apply the chain rule of probability.
4. Test whether two events are independent. Tell independence apart from
   mutual exclusivity.
5. State and apply Bayes' theorem. Correctly pick out the prior, likelihood,
   evidence and posterior.
6. Explain the base-rate fallacy. Work through a medical-testing example
   correctly.
7. Explain why a likelihood is not a probability distribution over parameters.
8. Spot where each of these ideas appears in machine learning: classifiers,
   language models and evaluation metrics.

## 2. Why This Matters

Machine learning models do not output answers. They output probability
distributions: a spread of chances over the possible answers. The answer is
whatever you decide to do with that spread.

A classifier does not say "cat". It gives 0.87 to cat and 0.13 to dog, and some
later step picks the argmax (the option with the highest score). A language
model does not write a sentence in one go. It produces a distribution over the
next token (a word or piece of a word), again and again
({{ch:llm-decoding}}). A retrieval system does not find the right document. It
ranks documents by how relevant it thinks they are. Uncertainty is not some
unlucky leftover in these systems. It is the output format.

Conditional probability, in particular, is the shape of nearly everything here.
It means "the chance of one thing, given that you know another". Every
supervised model estimates $p(y \given \vec{x})$: the distribution over
outputs given an input. A language model estimates
$p(\text{next token} \given \text{context})$. Once you see that, a lot of
machinery that looks different turns out to be the same machinery.

And Bayes' theorem is where most people's gut feeling fails hardest. The
base-rate fallacy in {{sec:6-mathematical-foundation}} is not a party trick for
statistics classes. It is the reason a model with 99% accuracy on a rare
condition can be nearly useless in real use. It is also the reason precision
and recall exist as separate metrics ({{ch:ml-metrics}}).

## 3. Prerequisites

You need {{ch:math-notation}} for set notation, summation and indicator
functions. You need {{ch:math-functions}} for logarithms. Logs matter here
because probabilities are almost always handled in log space (as their
logarithms), to avoid numbers that are too tiny for a computer.

## 4. Intuitive Explanation

### 4.1 What a probability is

A {{term:probability-term}} is a number between 0 and 1. It measures how
strongly you expect an outcome. Nobody argues about that. What it *means* is
another matter. There are two long-standing views:

**Frequentist.** A probability is how often an outcome happens over many
repeated tries, in the long run. "This coin lands heads with probability 0.5"
means that over many flips, about half come up heads.

**Bayesian.** A probability is a degree of belief: how confident you are.
"There is a 30% chance it rains tomorrow" cannot be a long-run frequency,
because tomorrow happens only once. But it is still a perfectly meaningful
statement about your confidence, given the evidence you have.

This book uses both views, because machine learning uses both. It says which
one is meant wherever the difference affects the argument. Cross-validation
estimates are frequentist. A language model's token distribution is closer to a
Bayesian degree of belief. And the argument in {{ch:math-inference}} about what
a confidence interval means depends entirely on the difference.

Importantly, the arithmetic is the same under both views. The axioms in
{{sec:5-formal-explanation}} do not care which philosophy you hold.

### 4.2 The sample space is where errors begin

Before you compute any probability, you must be clear about the set of all
possible outcomes. This is the {{term:sample-space}}. It sounds like a
formality. In fact it is where most mistakes happen.

Here is the classic example. A family has two children. You learn that at
least one is a girl. What is the probability that both are girls?

The gut answer is 1/2: the other child is either a girl or a boy. That is
wrong. List the sample space for two children, in birth order:
$\{GG, GB, BG, BB\}$. Each is equally likely. Learning "at least one is a girl"
rules out only $BB$. That leaves three equally likely outcomes, and only one of
them is
$GG$. The answer is **1/3**.

The gut answer quietly used the sample space $\{GG, GB\}$. It treated "the
other child" as one clearly defined child. But the information you were given
does not point to a specific child. The arithmetic was never the problem. The
listing of outcomes was.

> IMPORTANT: When a probability answer feels wrong, write out the sample space
> in full before you doubt the arithmetic. In machine learning this habit shows
> up as being exact about *what you are conditioning on* (what you assume is
> already known). The probability of a token given the text before it is not
> the same as the probability of that token in general. Mixing the two up is
> the same kind of error.

### 4.3 Conditioning is restricting and renormalising

{{term:conditional-probability}} is the probability of $A$ given that $B$ has
happened. It is not a new kind of quantity. It is ordinary probability,
computed in a shrunken world.

$$
\Prob(A \given B) = \frac{\Prob(A \cap B)}{\Prob(B)}
$$ (eq:conditional)

Throw away every outcome that does not fit with $B$. Then rescale what is left
so the probabilities add up to 1 again. This rescaling is called
*renormalising*, and the bottom of the fraction does exactly that job.

In plain words: if you know it rained, you only look at the rainy days, and ask
what fraction of *those* had your event.

This picture makes the two-children puzzle obvious. Conditioning on "at least
one girl" throws away $BB$, leaving three outcomes. Renormalising gives each a
probability of 1/3. And $GG$ is one of them.

Notice also that {{eq:conditional}} has exactly the structure of a softmax
({{ch:math-functions}}): restrict to a set, then divide by the total over that
set. A language model's next-token distribution is a conditional probability
computed with exactly this pattern.

### 4.4 Bayes' theorem reverses the question

You usually know one conditional probability and want the reverse one.

A test for a disease is described by $\Prob(\text{positive} \given
\text{disease})$ — how often it fires when the disease is there.
That is what the maker of the test measures.
But a patient who tests positive wants
$\Prob(\text{disease} \given \text{positive})$. That is a different number,
and sometimes a *wildly* different one.

{{term:bayes-theorem}} turns one into the other:

$$
\Prob(H \given E) = \frac{\Prob(E \given H)\,\Prob(H)}{\Prob(E)}
$$ (eq:bayes)

The four pieces have names worth learning, because they come up again and
again in machine learning:

- $\Prob(H)$ — the **prior**: what you believed before seeing the evidence.
- $\Prob(E \given H)$ — the **likelihood**: how well the hypothesis (your
  guess about what is true) explains the evidence.
- $\Prob(E)$ — the **evidence**, also called the marginal likelihood: how
  likely the evidence is overall.
- $\Prob(H \given E)$ — the **posterior**: what you believe after updating.

Here is the theorem in one sentence: *the posterior is proportional to the
likelihood times the prior.* Evidence does not replace what you believed
before. It reweights it. Suppose the prior is extreme, like a disease that
affects one person in ten thousand. Then even strong evidence may leave the
posterior small. That is the base-rate fallacy in a sentence.

In plain words: a rare thing stays fairly unlikely even after one good clue,
because there were so few chances for it to be true to begin with.

## 5. Formal Explanation

### 5.1 The axioms

Let $\Omega$ be the sample space. Events are subsets of $\Omega$ (groups of
outcomes). A probability measure $\Prob$ obeys three rules:

$$
\Prob(A) \ge 0 \quad\text{for every event } A
$$ (eq:axiom-nonneg)

$$
\Prob(\Omega) = 1
$$ (eq:axiom-total)

$$
\Prob\!\left(\bigcup_i A_i\right) = \sum_i \Prob(A_i)
\quad\text{for pairwise disjoint } A_i
$$ (eq:axiom-additivity)

In words: probabilities are never negative; something in the sample space
always happens; and for events that cannot overlap, you add their
probabilities. Everything else follows from these. Some quick consequences:

$$
\Prob(A^{c}) = 1 - \Prob(A), \qquad
\Prob(\varnothing) = 0, \qquad
A \subseteq B \implies \Prob(A) \le \Prob(B)
$$ (eq:axiom-consequences)

$$
\Prob(A \cup B) = \Prob(A) + \Prob(B) - \Prob(A \cap B)
$$ (eq:inclusion-exclusion)

{{eq:inclusion-exclusion}} is called inclusion-exclusion. You subtract the
overlap because adding both probabilities counts it twice. When the events are
disjoint (cannot both happen), it shrinks back to {{eq:axiom-additivity}}.

### 5.2 Conditional probability and the chain rule

{{eq:conditional}} defines conditioning, as long as $\Prob(B) > 0$. Moving
terms around gives the **product rule**:

$$
\Prob(A \cap B) = \Prob(A \given B)\,\Prob(B) = \Prob(B \given A)\,\Prob(A)
$$ (eq:product-rule)

Extending it to many events gives the **chain rule of probability**:

$$
\Prob(A_1 \cap \cdots \cap A_n)
  = \Prob(A_1)\prod_{i=2}^{n}\Prob\!\left(A_i \given A_1 \cap \cdots \cap A_{i-1}\right)
$$ (eq:chain-rule-prob)

{{eq:chain-rule-prob}} is not a technical detail. It is the whole mathematical
basis of autoregressive language modelling ("autoregressive" means producing
one piece at a time, each based on the pieces before). The probability of a
sequence of tokens splits into a product. Each factor is one token's
probability, given all the tokens before it:

$$
p(t_1, \ldots, t_n) = \prod_{i=1}^{n} p(t_i \given t_1, \ldots, t_{i-1})
$$ (eq:autoregressive)

A language model is a machine that estimates one factor of
{{eq:autoregressive}} ({{ch:llm-next-token}}). Causal masking
({{ch:tf-masking-kv}}) exists entirely to make sure each factor only looks at
what came before it.

In plain words: the chance of a whole sentence is the chance of the first
word, times the chance of the second word given the first, and so on.

> MATH NOTE: Taking logs of {{eq:autoregressive}} turns the product into a sum,
> $\log p(t_{1:n}) = \sum_i \log p(t_i \given t_{<i})$. You need this for two
> reasons. First, it is numerically necessary: a product of thousands of
> probabilities underflows (becomes too small for the computer, which rounds it
> to zero). Second, it is why model quality is reported as the *average*
> log-probability per token. Perplexity is the exponential of the negative of
> that average.

### 5.3 Independence

Events $A$ and $B$ are {{term:statistical-independence}} when

$$
\Prob(A \cap B) = \Prob(A)\,\Prob(B)
$$ (eq:independence)

An equivalent statement is $\Prob(A \given B) = \Prob(A)$: knowing $B$ tells
you nothing about $A$.

> WARNING: Independence and mutual exclusivity are opposites, not two words for
> the same thing. People mix them up very often. Mutually exclusive events
> *cannot* both happen. So if you learn one happened, you know the other did
> not. That is the strongest possible dependence. Formally, if $A$ and $B$ are
> disjoint and each has positive probability, then
> $\Prob(A \cap B) = 0 \neq \Prob(A)\Prob(B)$. So they must be *dependent*.

**Conditional independence** means $A$ and $B$ are independent once you know
$C$. You write it as

$$
\Prob(A \cap B \given C) = \Prob(A \given C)\,\Prob(B \given C)
$$ (eq:conditional-independence)

This is the assumption behind naive Bayes ({{ch:ml-knn-nb}}): the features are
assumed to be conditionally independent given the class. The assumption is
nearly always false, and yet the classifier often works anyway. That chapter
looks at why.

### 5.4 Marginalisation and total probability

To get rid of a variable you do not care about, add up over all its values.
This is called *marginalising*. Take a partition $\{B_1, \ldots, B_k\}$ of the
sample space (a split into pieces that do not overlap and cover everything).
Then:

$$
\Prob(A) = \sum_{i=1}^{k}\Prob(A \cap B_i) = \sum_{i=1}^{k}\Prob(A \given B_i)\,\Prob(B_i)
$$ (eq:total-probability)

This is the **law of total probability**. It is how you usually compute the
bottom of {{eq:bayes}}. You rarely know the evidence $\Prob(E)$ directly. But
you can always build it from the likelihoods and priors.

### 5.5 Bayes' theorem

Combine {{eq:conditional}} with {{eq:product-rule}}:

$$
\Prob(H \given E) = \frac{\Prob(E \given H)\,\Prob(H)}{\Prob(E)}
$$

Then expand the bottom with {{eq:total-probability}} over hypotheses
$H_1, \ldots, H_k$:

$$
\Prob(H_j \given E) = \frac{\Prob(E \given H_j)\,\Prob(H_j)}
                            {\sum_{i=1}^{k}\Prob(E \given H_i)\,\Prob(H_i)}
$$ (eq:bayes-expanded)

The bottom does not depend on which hypothesis you are looking at. So people
often drop it:

$$
\Prob(H \given E) \propto \Prob(E \given H)\,\Prob(H)
$$ (eq:bayes-proportional)

*Posterior is proportional to likelihood times prior.* Sometimes you only need
to compare hypotheses, for example when taking an argmax. Then the normalising
constant (the dividing number) does not matter, and you save the work of
computing it.

### 5.6 The likelihood is not a distribution over hypotheses

Take $\Prob(E \given H)$ and fix $E$ at what you actually observed. Now read it
as a function of $H$. That is called the {{term:likelihood-term}}, written
$L(H)$.

It is not a probability distribution over $H$. It does not add up (or
integrate) to 1 across hypotheses, and there is no reason it should. It is a
slice through a function taken in the wrong direction.

In plain words: the likelihood scores how well each guess explains the data.
The scores are not shares of a whole, so they need not add to 1.

This matters because the two most common estimation methods differ in exactly
this point. **Maximum likelihood** picks
$\argmax_{H} L(H)$ and ignores the prior. **Maximum a posteriori** picks
$\argmax_{H} L(H)\Prob(H)$ and includes it. Regularisation, as
{{ch:math-optimization}} shows, is exactly a prior in disguise. An $L_2$ penalty
is a Gaussian prior on the weights, and an $L_1$ penalty is a Laplace prior.

## 6. Mathematical Foundation

### 6.1 The base-rate fallacy, worked properly

This is the most important calculation in the chapter.

A disease affects 1 in 1,000 people. A test has 99% sensitivity: it correctly
spots 99% of people who have the disease. It has 95% specificity: it correctly
clears 95% of people who do not. You test positive. What is the probability
that you have the disease?

Most people, including most doctors when surveyed, answer around 95% or 99%.
The correct answer is about **1.9%**.

Set it up. Let $D$ mean having the disease, and $+$ mean a positive test.

$$
\Prob(D) = 0.001, \qquad
\Prob(+ \given D) = 0.99, \qquad
\Prob(+ \given D^{c}) = 0.05
$$

The false-positive rate is $1 - 0.95 = 0.05$. Compute the evidence with
{{eq:total-probability}}:

$$
\Prob(+) = (0.99)(0.001) + (0.05)(0.999) = 0.00099 + 0.04995 = 0.05094
$$ (eq:evidence-computed)

Then apply Bayes:

$$
\Prob(D \given +) = \frac{(0.99)(0.001)}{0.05094} = \frac{0.00099}{0.05094} \approx 0.0194
$$ (eq:posterior-computed)

About 1.9%. In plain words: fewer than 2 in every 100 people who test positive
actually have the disease.

You can see why directly in {{eq:evidence-computed}}. Picture 100,000 people.
100 have the disease, and 99 of them test positive. But 99,900 do not have it,
and 5% of those — 4,995 people — also test positive. The false positives
outnumber the true positives fifty to one. That happens purely because the
healthy group is a thousand times larger. The test is *good*. The base rate
(how common the disease is to begin with) is what dominates.

{#tbl:base-rate caption="The base-rate calculation as a contingency table over 100,000 people. The bottom-left cell is what intuition ignores."}

| | Test positive | Test negative | Total |
|---|---|---|---|
| **Has disease** | 99 | 1 | 100 |
| **No disease** | 4,995 | 94,905 | 99,900 |
| **Total** | 5,094 | 94,906 | 100,000 |

$\Prob(D \given +) = 99 / 5{,}094 \approx 1.94\%$.

> IMPORTANT: This is not a puzzle about medicine. Think of a fraud detector
> with 99% accuracy, on a problem where 0.1% of transactions are fraud. It will
> bury its operators in false alarms. It is also why accuracy is a nearly
> useless metric for imbalanced problems (where one class is much rarer than
> the other). Precision — which is exactly
> $\Prob(D \given +)$ — is the number that matters. {{ch:ml-metrics}} and
> {{ch:ds-leakage}} come back to this in depth.

### 6.2 Updating twice

Bayesian updates stack. Suppose you take a second, independent test and it is
also positive. The posterior from the first test becomes the prior for the
second:

$$
\Prob(D) = 0.0194 \;\longrightarrow\;
\Prob(D \given ++) = \frac{(0.99)(0.0194)}{(0.99)(0.0194) + (0.05)(0.9806)} \approx 0.281
$$ (eq:second-update)

Two positives: 28%. A third would give about 89%. Evidence builds up by
multiplication. This step-by-step pattern — today's posterior becomes
tomorrow's prior — is the whole engine of Bayesian inference.

It also explains a practical rule. When the base rate is low, repeating a test
tells you far more than making a single test better.

### 6.3 Odds make Bayes easy

Bayes' theorem is easier to handle in odds form. Odds compare the chance
something is true with the chance it is false. Define the odds of a hypothesis
as $\text{odds}(H) = \Prob(H)/\Prob(H^{c})$. Then

$$
\underbrace{\frac{\Prob(H \given E)}{\Prob(H^{c} \given E)}}_{\text{posterior odds}}
= \underbrace{\frac{\Prob(E \given H)}{\Prob(E \given H^{c})}}_{\text{likelihood ratio}}
\times
\underbrace{\frac{\Prob(H)}{\Prob(H^{c})}}_{\text{prior odds}}
$$ (eq:bayes-odds)

The evidence term cancels out completely, because it appears on both the top
and the bottom.

For the disease example: prior odds $= 0.001/0.999 \approx 1/999$. The
likelihood ratio $= 0.99/0.05 = 19.8$. Posterior odds
$= 19.8/999 \approx 0.0198$. Turning that back into a probability gives
$0.0198/(1 + 0.0198) \approx 0.0194$ ✓.

The likelihood ratio of 19.8 is the honest measure of how much the test tells
you. It multiplies your odds by about twenty. But you started from odds of 1 in
999. Making that twenty times bigger is still not enough.

In plain words: a twentyfold boost to a long shot is still a long shot.

> MATH NOTE: Taking logs of {{eq:bayes-odds}} turns it into addition:
> log-posterior-odds = log-likelihood-ratio + log-prior-odds. On the log-odds
> scale, evidence simply adds up. This is exactly the scale logistic regression
> works on. Its output before the sigmoid is a log-odds. That is why the
> sigmoid's inverse is called the logit ({{ch:math-functions}}). And it is why
> adding up independent pieces of evidence in a linear model is a reasonable
> thing to do ({{ch:ml-logistic}}).

## 7. Implementation

```python {tier=A name=probability-and-bayes}
"""Probability axioms, conditioning, independence, and Bayes — all checked
numerically against simulation rather than asserted.
"""
import numpy as np

rng = np.random.default_rng(0)

# --- the two-children puzzle, by enumeration and by simulation --------------
space = ["GG", "GB", "BG", "BB"]
at_least_one_girl = [s for s in space if "G" in s]
both_girls = [s for s in at_least_one_girl if s == "GG"]
print(f"enumeration : P(both girls | at least one girl) = "
      f"{len(both_girls)}/{len(at_least_one_girl)} = "
      f"{len(both_girls)/len(at_least_one_girl):.4f}")

trials = rng.integers(0, 2, size=(400_000, 2))       # 0 = boy, 1 = girl
has_girl = trials.sum(axis=1) >= 1
both = trials.sum(axis=1) == 2
print(f"simulation  : {both.sum() / has_girl.sum():.4f}   <- 1/3, not 1/2")
assert abs(both.sum() / has_girl.sum() - 1/3) < 0.01

# --- independence vs mutual exclusivity -------------------------------------
# Two fair dice. A = "first is 6", B = "second is 6" -> independent.
# C = "sum is 2",  D = "sum is 12"  -> mutually exclusive, hence DEPENDENT.
d1 = rng.integers(1, 7, size=300_000)
d2 = rng.integers(1, 7, size=300_000)
A, B = d1 == 6, d2 == 6
C, D = (d1 + d2) == 2, (d1 + d2) == 12

print(f"\nP(A)P(B) = {A.mean() * B.mean():.5f}  vs  P(A and B) = "
      f"{(A & B).mean():.5f}   -> independent")
print(f"P(C)P(D) = {C.mean() * D.mean():.7f}  vs  P(C and D) = "
      f"{(C & D).mean():.7f}   -> mutually exclusive means DEPENDENT")

# --- eq. 7.13: Bayes, and the base-rate fallacy -----------------------------
def bayes(prior, sensitivity, false_positive_rate):
    """P(D | +) from the prior, P(+|D), and P(+|not D)."""
    evidence = sensitivity * prior + false_positive_rate * (1 - prior)
    return sensitivity * prior / evidence


prior, sens, fpr = 0.001, 0.99, 0.05
post = bayes(prior, sens, fpr)
print(f"\nP(disease) = {prior}, sensitivity = {sens}, "
      f"false-positive rate = {fpr}")
print(f"P(disease | positive) = {post:.4f}  ({post:.2%})")
assert abs(post - 0.0194) < 0.0005

# The contingency table of table 7.1, from a simulated population.
N = 1_000_000
sick = rng.random(N) < prior
positive = np.where(sick, rng.random(N) < sens, rng.random(N) < fpr)
print(f"\nsimulated population of {N:,}:")
print(f"  sick and positive     : {int((sick & positive).sum()):>7,}")
print(f"  healthy and positive  : {int((~sick & positive).sum()):>7,}")
print(f"  P(sick | positive)    : {(sick & positive).sum()/positive.sum():.4f}")

# --- eq. 7.15: sequential updating ------------------------------------------
print("\nrepeated independent positive tests:")
p = prior
for k in range(1, 6):
    p = bayes(p, sens, fpr)
    print(f"  after {k} positive test(s): {p:.4f}  ({p:.1%})")

# --- eq. 7.16: the odds form -------------------------------------------------
prior_odds = prior / (1 - prior)
lr = sens / fpr
posterior_odds = lr * prior_odds
print(f"\nprior odds      : {prior_odds:.6f}  (about 1 in {1/prior_odds:.0f})")
print(f"likelihood ratio: {lr:.2f}   <- how much one test multiplies your odds")
print(f"posterior odds  : {posterior_odds:.6f}")
print(f"back to probability: {posterior_odds/(1+posterior_odds):.4f}  <- matches")
assert np.isclose(posterior_odds / (1 + posterior_odds), post)

# --- how the answer depends on the base rate --------------------------------
print(f"\n{'base rate':>12} {'P(disease | positive)':>22}")
for br in (0.0001, 0.001, 0.01, 0.1, 0.5):
    print(f"{br:>12.4f} {bayes(br, sens, fpr):>21.1%}")
print("The test never changed. Only the prior did.")

# --- eq. 7.9: the chain rule, and why language models use logs --------------
seq_probs = rng.uniform(0.05, 0.6, size=1500)       # per-token probabilities
print(f"\nproduct of 1500 token probabilities: {np.prod(seq_probs)}  <- underflow")
total_logp = np.sum(np.log(seq_probs))
print(f"sum of their logs                  : {total_logp:.2f}")
print(f"average log-prob per token         : {total_logp/len(seq_probs):.4f}")
print(f"perplexity = exp(-avg log-prob)    : "
      f"{np.exp(-total_logp/len(seq_probs)):.2f}")
```

## 8. Practical Example

Spam filtering is the classic use of Bayes' theorem. Building a small spam
filter makes the abstract pieces concrete.

```python {tier=A name=naive-bayes-spam}
"""A naive Bayes spam filter, from Bayes' theorem and nothing else.

'Naive' names the conditional-independence assumption of eq. 7.11: words are
treated as independent given the class. That is plainly false — 'free' and
'money' co-occur — and the classifier works well anyway. Chapter 35 examines why.
"""
import numpy as np
from collections import Counter

train = [
    ("win free money now claim prize", "spam"),
    ("free money click here now", "spam"),
    ("claim your free prize today", "spam"),
    ("urgent win cash prize claim", "spam"),
    ("meeting moved to tuesday morning", "ham"),
    ("please review the attached report", "ham"),
    ("lunch tomorrow at the usual place", "ham"),
    ("the report is attached for review", "ham"),
    ("can we move the meeting to friday", "ham"),
]

classes = ["spam", "ham"]
docs = {c: [t for t, lab in train if lab == c] for c in classes}
vocab = sorted({w for t, _ in train for w in t.split()})

# Priors: P(class), estimated as the class frequency.
priors = {c: len(docs[c]) / len(train) for c in classes}

# Likelihoods: P(word | class), with add-one (Laplace) smoothing so that a word
# unseen in a class gets a small probability rather than zero. Without it, one
# unseen word would zero the entire product — the classic naive Bayes failure.
counts = {c: Counter(w for t in docs[c] for w in t.split()) for c in classes}
totals = {c: sum(counts[c].values()) for c in classes}


def log_likelihood(word, c):
    return np.log((counts[c][word] + 1) / (totals[c] + len(vocab)))


def classify(text):
    """Return log-posteriors, using eq. 7.14 in log space."""
    words = [w for w in text.split() if w in vocab]
    scores = {}
    for c in classes:
        scores[c] = np.log(priors[c]) + sum(log_likelihood(w, c) for w in words)
    # Normalise the log-scores into probabilities (the log-sum-exp of Ch. 2).
    mx = max(scores.values())
    exp = {c: np.exp(scores[c] - mx) for c in classes}
    z = sum(exp.values())
    return {c: exp[c] / z for c in classes}


print(f"priors: {priors}\n")
for msg in ["free money claim now",
            "the meeting is moved to tuesday",
            "please review the free report",
            "win prize"]:
    p = classify(msg)
    verdict = max(p, key=p.get)
    print(f"{msg:<38} -> {verdict:<5} (spam {p['spam']:.3f})")

# The most discriminative words are those with the largest likelihood ratio —
# exactly the quantity in the odds form of Bayes (eq. 7.16).
print("\nmost spam-indicative words by likelihood ratio (eq. 7.16):")
ratios = {w: log_likelihood(w, "spam") - log_likelihood(w, "ham") for w in vocab}
for w, r in sorted(ratios.items(), key=lambda kv: -kv[1])[:5]:
    print(f"  {w:<10} log-likelihood-ratio {r:+.3f}  (x{np.exp(r):.1f} odds)")
```

Three things in that code are worth naming, because they apply far beyond
spam.

**Smoothing is not optional.** A word never seen in a class would get
probability zero. One zero factor wipes out the whole product. Add-one
smoothing (pretending you saw every word one extra time) is the crudest fix.
The general principle comes back again and again in machine learning: never
give exactly zero probability to something just because you have not seen it
yet.

**Everything happens in log space.** Multiplying dozens of small probabilities
underflows. This is {{ch:math-functions}}'s argument, put to use.

**The likelihood ratio shows which features carry information.** The odds form
of Bayes' theorem tells you more than how to classify. It tells you *which
evidence decided the outcome*. That is the start of interpretability
(understanding why a model did what it did).

## 9. Common Mistakes

**Confusing $\Prob(A \given B)$ with $\Prob(B \given A)$.** The prosecutor's
fallacy, the base-rate fallacy and most misreadings of medical test results
are all this one error.

**Ignoring the base rate.** A test's accuracy tells you almost nothing about
the chance of the condition after a positive result. You need the prior.

**Treating mutually exclusive events as independent.** They are as dependent as
events can be. See the warning in {{sec:5-formal-explanation}}.

**Getting the sample space wrong.** Write it out in full whenever an answer
feels surprising.

**Reading a p-value as $\Prob(H_0 \given \text{data})$.** It is
$\Prob(\text{data or more extreme} \given H_0)$. The condition runs the other
way. {{ch:math-inference}} covers this properly.

**Giving zero probability to events you have not seen.** One zero factor
destroys a product. Smooth.

**Multiplying probabilities as plain numbers.** They underflow. Work in logs.

**Assuming independence because it is convenient.** Naive Bayes does this on
purpose, and says so in its name. Doing it by accident is the problem. One
example is treating correlated validation folds as independent samples. That
gives confidence intervals that are far too narrow ({{ch:mle-splits}}).

## 10. Connection to Previous Chapters

{{ch:math-notation}} supplied set notation. Events are sets, and
{{eq:inclusion-exclusion}} is a statement about sets. It also supplied the
indicator function. {{ch:math-random-vars}} will show that its expected value
is a probability. {{ch:math-functions}} supplied the logarithm, without which
you could not compute {{eq:autoregressive}}. It also supplied the log-sum-exp
trick used in {{sec:8-practical-example}}.

Looking ahead: {{ch:math-random-vars}} replaces events with random variables,
and introduces distributions and expected values. {{ch:math-covariance}}
measures how variables relate. That gives a number for the dependence discussed
here. {{ch:math-inference}} asks what you can conclude from a limited sample.
It meets the $\Prob(A \given B)$ versus $\Prob(B \given A)$ mix-up again, in
the form of p-values.

Beyond Part I: {{ch:ml-knn-nb}} builds the classifier of
{{sec:8-practical-example}} properly. {{ch:ml-metrics}} shows that precision
is
$\Prob(\text{positive class} \given \text{predicted positive})$, so it depends
on the base rate. {{ch:llm-next-token}} is {{eq:autoregressive}} in action.
And {{ch:math-optimization}} shows that regularisation is a prior.

## 11. Exercises

**Beginner**

1. You roll a fair six-sided die. Give $\Prob(\text{even})$,
   $\Prob(> 4)$, and $\Prob(\text{even or} > 4)$.
2. You flip two fair coins. Write out the sample space. Give
   $\Prob(\text{exactly one head})$.
3. Suppose $\Prob(A) = 0.3$ and $\Prob(B) = 0.5$, and they are independent.
   Compute $\Prob(A \cap B)$ and $\Prob(A \cup B)$.
4. A bag holds 3 red and 7 blue balls. You draw two without putting the first
   back. What is the probability both are red?
5. State Bayes' theorem. Name all four terms.

**Intermediate**

6. Redo the base-rate example with a base rate of 1 in 100 instead of 1 in
   1,000. How much does the posterior change?
7. In the same example, which helps the posterior more: raising sensitivity
   from 99% to 99.9%, or raising specificity from 95% to 99%? Compute both.
8. Show that if $A$ and $B$ are independent, so are $A$ and $B^{c}$.
9. Give two events that are conditionally independent given a third, but not
   independent on their own.
10. Explain why a likelihood does not integrate to 1 over hypotheses. Give a
    concrete example.
11. Use {{eq:bayes-odds}} to work out how many positive tests in a row you need
    to push the posterior above 95% in the running example.

**Advanced**

12. Derive {{eq:bayes-odds}} from {{eq:bayes}}. Show where the evidence term
    cancels.
13. Prove the chain rule {{eq:chain-rule-prob}} by induction from
    {{eq:product-rule}}.
14. Simpson's paradox: build a dataset where a treatment looks helpful inside
    every subgroup but harmful overall. Explain it in terms of conditioning.
15. Show that the naive Bayes decision rule is linear in the log-space of word
    counts. Relate this to logistic regression.

**Implementation**

16. Write `bayes_update(prior, likelihood_ratio)` working in odds space. Use it
    to reproduce the step-by-step updates in {{sec:6-mathematical-foundation}}.
17. Simulate the two-children puzzle for both wordings: "at least one is a
    girl" and "the elder is a girl". Explain why the answers differ.
18. Extend the spam filter so that, for each classification, it reports the
    three words that did most to decide it.
19. Show by experiment that removing add-one smoothing from the spam filter
    makes it fail badly. Describe exactly when this happens.

**Reasoning**

20. A model reaches 99.9% accuracy at detecting a condition found in 0.05% of
    cases. Is it useful? What would you need to know to decide?
21. Language models are trained on {{eq:autoregressive}}, which conditions each
    token only on what comes before it. What does that factorisation make easy?
    What does it make hard?

## 12. Chapter Summary

A probability is a number in $[0,1]$ that measures how strongly you expect an
outcome. You can read it as a long-run frequency or as a degree of belief. The
arithmetic is the same either way. The reading matters when you say what a
result means.

The three axioms — never negative, total of 1, and adding up over events that
cannot overlap — produce everything else. That includes inclusion-exclusion
and the complement rule. Most probability errors are not arithmetic errors.
They are sample space errors. So list the outcomes in full when an answer
surprises you.

Conditioning shrinks the sample space and rescales it. The product rule extends
to the chain rule. The chain rule splits a joint probability into a product of
conditional ones. That split is exactly the definition of an autoregressive
language model.

Independence means $\Prob(A \cap B) = \Prob(A)\Prob(B)$: one event tells you
nothing about the other. Mutually exclusive events are as *dependent* as events
can be, not independent.

Bayes' theorem reverses a conditional: the posterior is proportional to the
likelihood times the prior. When the prior is extreme, strong evidence can
still leave the posterior small. That is the base-rate fallacy. It is why a
99%-accurate test for a 1-in-1,000 condition gives only a 1.9% posterior after
a positive result. In odds form the evidence term cancels, and evidence simply
multiplies the odds by the likelihood ratio. In log-odds form it adds.

The likelihood, read as a function of the hypothesis, is not a probability
distribution over hypotheses. Maximum likelihood ignores the prior. Maximum a
posteriori includes it. And regularisation is exactly a prior in disguise.
