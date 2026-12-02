---
id: part-01-assessment
status: final
---

## How to use this

There are four sections. Each one is harder than the one before, and each one
gives you less guidance.

The **knowledge check** tests whether you can state and use what Part I
covered. The **practical assignment** is the real test. It is a project that
needs most of the part at once. The **advanced challenge** gives you no
step-by-step route, and it is meant to take a while. The **interview
preparation** questions are pitched at what interviewers really ask, from
junior to senior level.

Do the practical assignment. It is worth more than the other three put
together. The reason is the same reason that writing backpropagation yourself
teaches you more than reading about it. In plain words: you learn to cook by
cooking, not by reading recipes.

---

## Knowledge Check

There are twenty questions. Answer them without looking anything up. Then
check your answer in the chapter named in brackets.

1. Before you even read an equation, what does the style of a symbol (bold,
   capital, italic and so on) tell you? What are the five categories?
   [{{ch:math-notation}}]

2. Work out $\sum_{i=3}^{1} i^{2}$ and $\prod_{i=3}^{1} i$. Notice the start is
   bigger than the end. Why are the answers what they are?
   [{{ch:math-notation}}]

3. What is the difference between $\max_x f(x)$ and $\argmax_x f(x)$? Which one
   does a classifier give you back? [{{ch:math-notation}}]

4. Give three different reasons why logarithms show up everywhere in machine
   learning. [{{ch:math-functions}}]

5. What is the largest value $\sigma'(x)$ can take, and at what input does it
   happen? What does this mean for a stack of ten sigmoid layers?
   [{{ch:math-functions}}]

6. State the log-sum-exp trick. What numerical failure (a computer arithmetic
   problem, such as numbers getting too big) does it prevent?
   [{{ch:math-functions}}]

7. What three things does a dot product measure? What does it *fail* to tell
   apart? [{{ch:math-vectors}}]

8. You pick two vectors in $\R^{1000}$ at random. What angle between them
   should you expect? Why does this matter for embeddings?
   [{{ch:math-vectors}}]

9. An $m \times n$ matrix is a map from which space to which space? State the
   rule for the shape of a product. [{{ch:math-matrices}}]

10. Why does a neural network need nonlinearities (bends) between its linear
    layers? Answer in one sentence, using the idea of composition (feeding one
    function into another). [{{ch:math-matrices}}]

11. Give the four norm axioms, the four rules every measure of length must
    follow. Which one does the squared $L_2$ norm break? [{{ch:math-norms}}]

12. Why does $L_1$ regularisation push some coefficients to exactly zero while
    $L_2$ does not? Answer with a picture in mind (geometrically).
    [{{ch:math-norms}}]

13. State the SVD and what each of its three factors means as a picture. Why
    does it exist for every matrix, when diagonalisation does not?
    [{{ch:math-eigen}}]

14. What does the Eckart-Young theorem promise? Why is that promise
    surprising? [{{ch:math-eigen}}]

15. A disease affects 1 in 1,000 people. A test has 99% sensitivity (it catches
    99% of sick people) and 95% specificity (it clears 95% of healthy people).
    You test positive. Roughly what is the chance you have the disease? Why is
    it so far from 99%? [{{ch:math-probability}}]

16. Does $\E[X + Y] = \E[X] + \E[Y]$ need X and Y to be independent? Does
    $\Var(X + Y) = \Var(X) + \Var(Y)$? Explain why the two answers differ.
    [{{ch:math-random-vars}}, {{ch:math-covariance}}]

17. Build two variables whose correlation is exactly zero, yet one fully
    determines the other. [{{ch:math-covariance}}]

18. What is $\Var(\vec{q}\T\vec{k})$ for independent $d$-dimensional vectors
    whose entries each have variance one? What two habits of deep-learning
    practice does it explain? [{{ch:math-covariance}}]

19. State exactly what a p-value is. Then state exactly what it is not.
    [{{ch:math-inference}}]

20. Why does the gradient point in the direction of steepest climb? Give the
    one-line argument. [{{ch:math-derivatives}}]

**Bonus.** For $f(x) = ax^{2}/2$, work out the largest learning rate at which
gradient descent stays stable (does not blow up). What is the version of this
result for many dimensions? [{{ch:math-optimization}}]

---

## Practical Assignment

### Build a linear model library from scratch

No scikit-learn and no PyTorch. Use NumPy only. The point is that every part
should be something you worked out yourself in Part I.

**What to build**

Build a small library with two estimators (model classes you can train):
`LinearRegression` and `LogisticRegression`. Each must support $L_1$ and $L_2$
regularisation. Each is trained by gradient descent. Each must report how
uncertain its results are.

```text
linmodels/
├── linmodels/
│   ├── __init__.py
│   ├── preprocessing.py    # StandardScaler with fit/transform separation
│   ├── linear.py           # LinearRegression
│   ├── logistic.py         # LogisticRegression
│   ├── optim.py            # gradient descent, momentum, SGD, schedules
│   ├── metrics.py          # losses, accuracy, R², confidence intervals
│   └── diagnostics.py      # condition number, gradient checking
├── tests/
└── demo.ipynb
```

**Requirements**

*Preprocessing.* Write a scaler with separate `fit` and `transform` steps. Fit
it on training data only. Write a test that fails if any statistics leak in
from the test set. In plain words: the scaler must never peek at the exam
answers. [{{ch:math-covariance}}, {{ch:ds-leakage}}]

*Models.* Both estimators offer `fit`, `predict`, and, where it makes sense,
`predict_proba`. The losses are mean squared error and cross-entropy. You must
derive cross-entropy from maximum likelihood yourself, not copy it.
[{{ch:math-optimization}}]

*Gradients.* Work out every gradient by hand. Write the working in a docstring
(the comment block at the top of a function). Then check each gradient against
central differences, a simple numerical estimate, to a tolerance of
$10^{-6}$. That means they must agree to about one part in a million. A model
whose gradient check fails does not count as working. [{{ch:math-derivatives}}]

*Numerical stability.* The logistic function must not overflow (produce a
number too big for the computer) for inputs of $\pm 1000$. Cross-entropy must
not produce `nan` ("not a number") for very confident predictions. Use the
techniques from {{ch:math-functions}}.

*Optimisation.* Implement plain gradient descent, momentum, and minibatch SGD.
Also implement at least one learning-rate schedule that meets the Robbins-Monro
conditions (the rules that make the step sizes shrink in a way that still lets
training settle). [{{ch:math-optimization}}]

*Regularisation.* Add $L_2$ by adding its gradient. Add $L_1$ by
soft-thresholding (shrinking each weight towards zero and snapping small ones to
exactly zero). A plain subgradient step will not give you exact zeros. Never
regularise the intercept, the constant offset term. [{{ch:math-norms}}]

*Diagnostics.* Report the condition number of the feature covariance matrix.
This number tells you how stretched the problem is. Print a warning when it is
above $10^{4}$, that is, ten thousand. Include a `gradient_check` utility.
[{{ch:math-eigen}}]

*Uncertainty.* Every metric you report must come with a confidence interval, a
range the true value probably lies in. An accuracy without one is an unfinished
result.
[{{ch:math-inference}}]

**Experiments to run and write up**

1. Train on standardised and on unstandardised features, at several learning
   rates. Show where training blows up. Link this to the condition number and
   to the $2/\lambda_{\max}$ threshold.
2. Try a range of $\lambda$ values for both penalties. Use data with 5 useful
   features and 55 useless ones. Plot the number of coefficients that are
   exactly zero against $\lambda$. Confirm that only $L_1$ produces them.
3. Compare batch sizes 1, 32, and full-batch. Give each the same budget of
   *gradient evaluations*, not the same number of steps. Report which one
   reaches the lower loss.
4. Compare two models on the same test set. Use both an unpaired and a paired
   test. Report how much data the unpaired test would need to reach the same
   conclusion.
5. Repeat the selection-bias experiment. Make 50 configurations that are all
   equally good. Pick the best one on validation data. Then measure how much
   that pick overstates its score on fresh data.

**Acceptance criteria**

- Gradient checks pass for every model and every regularisation setting.
- No `nan` at extreme inputs. Include the tests that prove it.
- On synthetic (made-up) data, the coefficients you recover fall inside the
  confidence intervals you report.
- $L_1$ produces exact zeros. $L_2$ does not.
- A written analysis of each experiment above that explains *why*, using
  Part I.

---

## Advanced Challenge

### Implement PCA from scratch, and use it to prove Eckart-Young empirically

No route is given. Everything you need is in {{ch:math-eigen}},
{{ch:math-covariance}} and {{ch:math-norms}}.

**Part A — Two routes to the same answer.** Implement PCA (principal component
analysis, which finds the main directions of spread in data) in two ways. First,
take the eigendecomposition of the covariance matrix. Second, take the SVD of
the centred data matrix (the data with each column's average subtracted). Prove
that the two agree, both with algebra and with numbers. Explain how the
eigenvalues of the first relate to the singular values of the second. Then find
out by experiment which route is more accurate on badly-conditioned data
(data where some directions are far more stretched than others), and explain
why.

**Part B — Test the optimality claim.** Eckart-Young says the truncated SVD
(keeping only the biggest pieces) is the best rank-$k$ approximation. Try to
beat it. Implement at least three other rank-$k$ approximations: random
projection, greedy column selection, and gradient descent directly on the
factors. Measure the Frobenius error (the overall size of the difference) of
each one, and compare it with the SVD's. Confirm that none wins. Explain what
would have to be true about the norm for one of them to win.

**Part C — Denoising.** Build a matrix that is truly rank-$r$, then add Gaussian
noise. Show that, for a range of $k$, the rank-$k$ truncation is *closer to the
clean signal* than the noisy observations are. In plain words: throwing
information away can bring you closer to the truth, because what you throw away
is mostly noise. Describe how the best $k$ depends on the noise level and on
$r$. This is the honest reason LoRA works ({{ch:ft-lora}}), and you are testing
when it holds.

**Part D — When it fails.** Build one matrix whose spectrum (its list of
singular values) falls so slowly that truncating it is worthless. Build another
where a single outlier row takes over the top singular vector. For each, explain
the failure. Suggest a check that would have caught it before you truncated.

**Deliverable.** A written report with code anyone can rerun, plots, and, most
importantly, the explanation of *why* in each part. A correct implementation
with no analysis is only half an answer.

---

## Interview Preparation

### Junior

1. What is a dot product, and what does it measure?
2. What does it mean for a matrix to be singular?
3. Explain the difference between variance and standard deviation.
4. What is a gradient? Which way does it point?
5. Why do we take the log of probabilities?
6. What is overfitting, in terms of bias and variance?
7. Why do you standardise features before training?

### Mid-level

8. Why does attention divide by $\sqrt{d_k}$? Derive it.
9. Explain why $L_1$ regularisation gives sparse models (many weights exactly
   zero) and $L_2$ does not.
10. What is the condition number, and why does it matter for training?
11. A model scores 94% on 1,000 test examples. How uncertain is that number?
    How much data would you need to halve that uncertainty?
12. Explain the chain rule and how it relates to backpropagation.
13. Why is SGD preferred over full-batch gradient descent?
14. What is the difference between correlation and independence?
15. Explain what a p-value means, and one thing people often get wrong about
    it.

### Senior

16. Why is reverse-mode differentiation the right choice for training neural
    networks? What does it cost?
17. Explain how PCA, LoRA, and low-rank approximation are connected.
18. In loss landscapes with very many dimensions, why are saddle points a bigger
    problem than local minima?
19. Derive the largest stable learning rate for a quadratic. Explain what that
    means for learning-rate schedules in practice.
20. Show that $L_2$ regularisation is the same as a Gaussian prior. What does
    the regularisation strength correspond to?
21. Your team tries 200 hyperparameter configurations and reports the best
    validation score. What is wrong with that number, and how big is the
    effect?
22. Two models differ by 0.4 percentage points on a shared benchmark. Walk
    through how you would decide whether the difference is real.

### Systems and judgement

23. A training run produces `nan` after 400 steps. List the causes from Part I
    that could be to blame, and the order in which you would check them.
24. A colleague suggests ranking 500 features by their correlation with the
    target and keeping the top 50. What is wrong with this, and what would you
    do instead?
25. Your model's loss stops improving well above zero. Give three different
    explanations, and an experiment that tells them apart.

---

## Before moving on

You are ready for {{part:2}} when you can do the following without looking
anything up:

- Read an equation you have not seen before, and name the type and shape of
  every symbol.
- Multiply two matrices, and state the size of the answer before you work it
  out.
- Explain what a dot product measures, and why cosine similarity divides it by
  the lengths.
- Use Bayes' theorem on a base-rate problem (one where the condition is rare)
  and get the surprising answer right.
- State what a p-value is without saying anything false.
- Work out a gradient by hand for a small function built from other functions,
  and check it with numbers.
- Explain why gradient descent works, and the two different ways it fails.

If several of these feel shaky, the knowledge check above names the chapter for
each one. It is worth going back. Everything from {{part:4}} onward assumes you
know this material and does not explain it again.
