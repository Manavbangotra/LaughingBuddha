---
id: ds-leakage
number: 28
part: III
tier: focused
status: reviewed
requires: [ds-feature-eng, ds-experiments]
provides: [data-leakage-term, target-leakage, temporal-leakage, group-leakage,
           training-serving-skew, class-imbalance, resampling, class-weighting]
citations: [kaufman2012, chawla2002]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define leakage precisely. Explain why it gives excellent validation scores
   and poor performance in production.
2. Name the four ways leakage gets in.
3. Find leakage in a pipeline you have never seen before.
4. Choose a validation scheme that matches how the model will be used.
5. Explain why accuracy means nothing when one class is much rarer than the
   other.
6. Choose between resampling, class weighting and threshold tuning.
7. Explain why resampling must happen inside the training fold only.

## 2. Why This Matters

Leakage is the usual reason a model that looked excellent during development
fails in production. {{cite:kaufman2012}} is the standard reference on it.

The pattern is always the same. Validation accuracy is 0.97. Everyone is happy.
The model ships, and performs at baseline — no better than a trivial guess.
Nothing crashed. No code was wrong. People often blame "distribution shift" (the
real world changing). But the real cause is that the validation score never
measured production performance in the first place. In plain words: the exam was
leaked, so the high mark meant nothing.

Leakage is so common because every way it happens looks sensible at the time.
Scaling the data before splitting it is tidy. Including every available column
is thorough. Shuffling before splitting is standard practice. Resampling to fix
imbalanced classes is recommended everywhere. Every one of these leaks. And every
one is what a competent person would do unless they had a specific reason not
to.

The second half of the chapter covers *class imbalance* — when one outcome is
much rarer than the other. It belongs here for two reasons. First, the standard
fixes for imbalance leak if you apply them in the wrong place. Second, imbalance
is where a misleading metric looks most like a leak: a model with 99.9% accuracy
that has learned nothing.

## 3. Prerequisites

You need {{ch:ds-feature-eng}} for target encoding and aggregates — the two most
common routes for leakage. You need {{ch:ds-experiments}} for the
randomisation-unit argument, which comes back here as group leakage. You need
{{ch:math-probability}} for base-rate reasoning, which explains the problems of
imbalance.

## 4. Intuitive Explanation

### 4.1 What leakage is

{{term:data-leakage-term}} is information the model can use during training that
will **not** be available when it makes a real prediction.

The test is a question about time and availability, not about statistics:

> At the moment this prediction must be made, in production, would this value
> actually be known?

If not, the feature leaks. The model learns to rely on it. Validation rewards
it. Then production cannot supply it — or supplies a different value.

```text
      training                         production
  ┌──────────────────┐            ┌──────────────────┐
  │ everything in    │            │ only what exists │
  │ the dataset      │   ──────▶  │ at prediction    │
  │ (including the   │            │ time             │
  │  future)         │            │                  │
  └──────────────────┘            └──────────────────┘
        ▲ leakage lives in the gap between these two
```

### 4.2 The four mechanisms

**{{term:target-leakage}}** — a feature that is a *result* of the outcome.
Examples: `cancellation_reason` when predicting cancellation. `discharge_date`
when predicting how long a hospital stay lasts. `days_to_payment` when predicting
whether a loan defaults. Each of these is filled in only *after* the thing you
are predicting has already happened.

**{{term:temporal-leakage}}** — training on data from after the moment of
prediction. Two things cause it automatically: shuffling time-ordered data before
splitting, and any aggregate computed over the whole history.

**{{term:group-leakage}}** — rows from the same entity end up in both the
training set and the test set. Examples: several visits by one patient, several
sessions by one user, several sentences from one document. The model memorises
the entity instead of learning the pattern. It is like testing a student on
questions they have already seen with only the numbers changed.

**Preprocessing leakage** — a fitted transformation computed over all the data.
Scalers, imputers (which fill in missing values), encoders and feature selection
all learn parameters from data. If they learn them from the full dataset, the
test set has influenced training.

### 4.3 Why it is invisible

Leakage raises no errors. And it produces exactly what everyone wants: a high
validation score. Three things make it hard to catch.

**It is rewarded.** Every incentive pushes you to accept a good number.

**It hides in sensible steps.** No single line of code looks wrong.

**Its symptom looks like other problems.** When a model performs worse in
production, people blame drift, a change in the data, or a coding mistake. All of
those really do happen. That is what makes the wrong explanation believable.

> IMPORTANT: The strongest warning sign is a validation score that is *too
> good*. A churn model with an AUC of 0.99 is not a triumph. (AUC is a score from
> 0.5, for random guessing, to 1, for perfect ranking.) Treat it as a leak until
> proven otherwise. Treat implausibly good results as bugs, and investigate them
> as urgently as you would a failure.

### 4.4 Class imbalance

When one class is rare, accuracy becomes useless. Imagine a fraud detector that
always says "not fraud". If only 0.1% of transactions are fraud, it scores 99.9%
accuracy — while catching nothing.

This is the base-rate problem from {{ch:math-probability}}, and the same
arithmetic applies. *Precision* is the probability that a transaction is really
fraud, given that the model flagged it. Precision depends on the *base rate* (how
common fraud is overall), not only on how good the model is.

## 5. Formal Explanation

### 5.1 A formal definition

Take instance $i$, whose prediction is made at time $t_i$. A feature $x_{ij}$
leaks if its value depends on information created after $t_i$, or on the target
$y_i$. The requirement is:

$$
x_{ij} = f(\text{data available at } t_i) \quad\text{— required}
$$ (eq:leakage-condition)

This way of stating it shows why you cannot, in general, detect leakage from the
data alone. Whether a value was available at $t_i$ is a fact about the systems
that produced it. It is not a fact about the column of numbers.

### 5.2 Validation schemes

Your validation scheme must copy how the model will be deployed. Always ask:
*what will the model see in production that it has not seen before?*

{#tbl:validation-schemes caption="Validation schemes and the leak each prevents. The right choice follows from how the model will be used."}

| Scheme | Prevents | Use when |
|---|---|---|
| Random k-fold | nothing structural | rows are genuinely independent |
| Stratified k-fold | class-imbalanced folds | classification with rare classes |
| Grouped k-fold | group leakage | repeated entities |
| Time-series split | temporal leakage | ordered data |
| Grouped + time split | both | the common real case |
| Nested CV | selection leakage | tuning and evaluating together |

**Nested cross-validation** needs special attention. Suppose you tune
hyperparameters on the same folds you use to report performance. Then the
reported score is too optimistic, by exactly the selection effect described in
{{ch:math-inference}}: you picked the settings that got lucky on those folds.
Nested CV fixes this. It uses an inner loop for tuning and a separate outer loop
for measuring performance.

### 5.3 Detecting leakage

Here are five checks, from cheapest to most expensive:

1. **Is the score believable?** Compare it with a sensible ceiling for the field,
   and with a trivial baseline.
2. **Which features dominate?** If one feature carries almost all the
   importance, that is the classic sign of a leak.
3. **Does one feature almost predict the target on its own?** Fit a model with
   just one feature, for each column, and look for anything strange.
4. **Check when each value becomes available.** For each feature, when is it
   filled in, compared with the moment of prediction?
5. **Shuffle the target.** Randomly reorder the target column and rerun the
   whole pipeline. Performance must fall to chance. If it does not, the pipeline
   itself leaks. This test is definitive.

The last check is the most powerful and the least used. It catches
preprocessing and selection leakage that no inspection of single features would
ever find.

### 5.4 Class imbalance: metrics

With imbalanced classes, accuracy is dominated by the majority class. Use these
instead:

$$
\text{precision} = \frac{TP}{TP + FP},
\qquad
\text{recall} = \frac{TP}{TP + FN}
$$ (eq:precision-recall)

Here TP counts true positives (correctly flagged), FP false positives (wrongly
flagged), and FN false negatives (missed). Precision is
$\Prob(\text{positive} \mid \text{predicted positive})$ — "when the model raises
the alarm, how often is it right?" This is exactly the base-rate-dependent
quantity from {{ch:math-probability}}. Recall is
$\Prob(\text{predicted positive} \mid \text{positive})$ — "of the real cases, how
many did the model catch?" Recall does not depend on the base rate.

**Precision depends on prevalence; recall does not.** (*Prevalence* is how common
the positive class is.) Take a model with fixed sensitivity and specificity —
fixed ability to catch positives and clear negatives. Its precision still changes
completely with the base rate. That is why a detector that worked in one market
can fail in another where the problem is rarer, even though the model has not
changed at all.

For imbalanced problems, the precision-recall curve tells you more than the ROC
curve. The ROC curve uses the false-positive rate, which divides by the huge
number of majority-class cases. So it barely moves, even when the model makes
many false alarms.

### 5.5 Class imbalance: remedies

{#tbl:imbalance-remedies caption="Remedies for class imbalance. Threshold tuning is the simplest and is frequently sufficient."}

| Remedy | Mechanism | Caution |
|---|---|---|
| Threshold tuning | move the decision boundary | **try this first** |
| {{term:class-weighting}} | weight the loss by inverse frequency | simple, no data change |
| Random oversampling | duplicate minority rows | overfits duplicates |
| Random undersampling | discard majority rows | discards information |
| SMOTE {{cite:chawla2002}} | synthesise between minority neighbours | interpolates into empty regions |
| Collect more minority data | fixes the actual problem | usually impossible |

*Threshold tuning* means changing the score above which the model says "yes".
*Class weighting* makes mistakes on the rare class cost more during training.
*Oversampling* copies rare rows; *undersampling* throws away common rows. SMOTE
creates new, synthetic rare rows between existing ones.

> WARNING: Any resampling must happen **inside the training fold only**. If you
> oversample before splitting, copies of the same rare row land in both train and
> test. The model is then tested on rows it memorised. This is group leakage,
> where the "group" is one duplicated row. It inflates validation scores
> enormously. {{sec:7-implementation}} measures it.

Threshold tuning is under-used. Train a well-calibrated model on the imbalanced
data with no resampling at all. Then pick the threshold that suits the trade-off
you care about. This often beats every resampling scheme. And because it changes
no data, it cannot leak.

## 6. Mathematical Foundation

### 6.1 Why precision depends on the base rate

Use Bayes' theorem ({{ch:math-probability}}). Let sensitivity be $s$ (the share
of real positives the model catches), the false-positive rate be $f$ (the share
of negatives it wrongly flags), and prevalence be $\pi$. Then:

$$
\text{precision} = \frac{s\pi}{s\pi + f(1-\pi)}
$$ (eq:precision-from-bayes)

Neither $s$ nor $f$ involves $\pi$. They are properties of the model. Precision
does involve it, and strongly.

Take a model with $s = 0.90$ and $f = 0.05$:

{#tbl:precision-by-prevalence caption="Precision at fixed model quality across prevalences. The model is identical in every row."}

| Prevalence | Precision |
|---|---|
| 50% | 94.7% |
| 10% | 66.7% |
| 1% | 15.4% |
| 0.1% | 1.8% |

The same model is excellent at 50% prevalence and nearly useless at 0.1%. At
0.1%, fewer than 2 of every 100 alarms are real. This is the base-rate fallacy
from {{ch:math-probability}} in practical form. It explains why a fraud model
tested on a balanced sample disappoints on live traffic.

> IMPORTANT: This has a direct consequence for resampling. If you balance the
> training data, the model behaves as if the prior were 50% instead of the true
> prevalence. So its output probabilities are systematically too high. You must
> recalibrate them before using them as probabilities. And if you only need a
> ranking (which cases are most suspicious), resampling gave you nothing that
> threshold tuning would not.

### 6.2 How much resampling before splitting inflates a score

Say the minority class has $n_{\min}$ rows. You oversample it by a factor $k$
before an 80/20 split. Each original minority row now has $k$ copies, scattered
at random across train and test.

The probability that a given original row has at least one copy in train *and*
at least one in test is

$$
\Prob(\text{split across}) = 1 - 0.8^{k} - 0.2^{k}
$$ (eq:duplicate-split)

For $k = 5$: $1 - 0.328 - 0.0003 = 0.672$. So two thirds of the minority rows
appear on both sides, and the model can simply memorise them.

The inflation is worst exactly where the imbalance is most severe, because that
is where $k$ has to be largest. In plain words: the technique fails worst in the
very situation it was chosen for.

### 6.3 The shuffled-target test

If you randomly shuffle the target, any honest pipeline must perform at chance
level. Formally, if $\tilde{y} = \sigma(y)$ for a random permutation (reordering)
$\sigma$, then $\tilde{y}$ is independent of $\mat{X}$, so

$$
\E[\text{AUC}] = 0.5
$$ (eq:shuffled-auc)

for any procedure that uses only $\mat{X}$ to predict $\tilde{y}$. An AUC of 0.5
means pure guessing.

So performance above chance *proves* that the *procedure* is using target
information it should not have. It might come from preprocessing fitted on all
the data, from feature selection that saw the labels, or from resampling before
splitting. It cannot come from a leaking feature, because no feature is related
to a shuffled target.

That makes it a strict test of the pipeline, not of the data. It is the only
check in {{sec:5-formal-explanation}} with that property.

## 7. Implementation

```python {tier=A name=leakage-detection}
"""The four leakage mechanisms, each demonstrated with its cost measured.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)


def auc(scores, labels):
    order = np.argsort(scores)
    ranks = np.empty(len(scores), dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    pos, neg = labels.sum(), (1 - labels).sum()
    if pos == 0 or neg == 0:
        return 0.5
    return (ranks[labels == 1].sum() - pos * (pos + 1) / 2) / (pos * neg)


def fit_logistic(X, y, steps=300, lr=0.4):
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        w -= lr * (X.T @ (p - y) / len(y))
    return w


def predict(X, w):
    X = np.column_stack([np.ones(len(X)), X])
    return 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))


# --- 1. target leakage --------------------------------------------------------
print("=" * 72)
print("1. TARGET LEAKAGE: a feature that is a consequence of the outcome")
print("=" * 72)
n = 8000
tenure = rng.normal(0, 1, n)
churn = (rng.random(n) < 1 / (1 + np.exp(-(-0.5 - 0.8 * tenure)))).astype(int)
# Only populated for churned users — it exists BECAUSE they churned.
cancel_survey = np.where(churn, rng.normal(3, 1, n), np.nan)
has_survey = (~np.isnan(cancel_survey)).astype(float)

split = n // 2
for label, cols in (("legitimate features only", [tenure]),
                    ("+ cancellation-survey flag", [tenure, has_survey])):
    X = np.column_stack(cols)
    w = fit_logistic(X[:split], churn[:split])
    print(f"  {label:<30} test AUC {auc(predict(X[split:], w), churn[split:]):.3f}")
print("  The second is near-perfect and worthless: the flag only exists after")
print("  the user has already churned (eq. 28.1).")

# --- 2. temporal leakage ------------------------------------------------------
print("\n" + "=" * 72)
print("2. TEMPORAL LEAKAGE: shuffling time-ordered data")
print("=" * 72)
T = 4000
t = np.arange(T)
level = np.cumsum(rng.normal(0, 1, T))              # a random walk
feature = level + rng.normal(0, 0.4, T)
y_t = (np.diff(level, prepend=level[0]) > 0).astype(int)

# WRONG: shuffle, then split.
idx = rng.permutation(T)
tr, te = idx[:T//2], idx[T//2:]
w = fit_logistic(feature[tr, None], y_t[tr])
shuffled_auc = auc(predict(feature[te, None], w), y_t[te])

# RIGHT: train on the past, test on the future.
w = fit_logistic(feature[:T//2, None], y_t[:T//2])
temporal_auc = auc(predict(feature[T//2:, None], w), y_t[T//2:])

print(f"  random shuffle split : AUC {shuffled_auc:.3f}")
print(f"  time-ordered split   : AUC {temporal_auc:.3f}")
print("  Shuffling lets the model interpolate between surrounding time points,")
print("  which it can never do in production.")

# --- 3. group leakage ---------------------------------------------------------
print("\n" + "=" * 72)
print("3. GROUP LEAKAGE: the same entity in train and test")
print("=" * 72)


def knn_predict(Xtr, ytr, Xte, k=3):
    """1-3 nearest neighbours. A model with the CAPACITY to memorise, which is
    what makes group leakage visible — a linear model cannot memorise and so
    cannot exhibit this leak at all."""
    d = np.abs(Xte[:, None, 0] - Xtr[None, :, 0])
    nn = np.argsort(d, axis=1)[:, :k]
    return ytr[nn].mean(axis=1)


n_users, per_user = 500, 10
user = np.repeat(np.arange(n_users), per_user)

# The feature identifies WHICH user a row belongs to (rows from one user
# cluster tightly), but carries no information about the label. The label
# depends on a per-user tendency that is NOT in the feature.
user_position = rng.normal(0, 5.0, n_users)          # visible via x
user_tendency = rng.normal(0, 2.0, n_users)          # hidden, drives y
x_g = user_position[user] + rng.normal(0, 0.05, len(user))
y_g = (rng.random(len(user)) <
       1 / (1 + np.exp(-user_tendency[user]))).astype(int)

# WRONG: split rows at random — the same user lands on both sides.
perm = rng.permutation(len(user))
tr, te = perm[:len(user) // 2], perm[len(user) // 2:]
row_auc = auc(knn_predict(x_g[tr, None], y_g[tr], x_g[te, None]), y_g[te])
overlap = len(set(user[tr]) & set(user[te])) / n_users

# RIGHT: split by user, so no user appears on both sides.
u_perm = rng.permutation(n_users)
train_users = set(u_perm[:n_users // 2].tolist())
mask = np.isin(user, list(train_users))
group_auc = auc(knn_predict(x_g[mask, None], y_g[mask], x_g[~mask, None]),
                y_g[~mask])

print(f"  random row split : AUC {row_auc:.3f}  "
      f"({overlap:.0%} of users appear in BOTH sides)")
print(f"  grouped split    : AUC {group_auc:.3f}  (0% overlap)")
print(f"  optimism from group leakage: {row_auc - group_auc:+.3f}")
print("  The feature carries NO information about the label — it only says")
print("  which user a row came from. The random split scores well anyway, by")
print("  looking up other rows from the same user. The grouped split is at")
print("  chance, which is the truth (Chapter 26's unit argument).")

# --- 4. preprocessing leakage, and the shuffled-target test -----------------
print("\n" + "=" * 72)
print("4. PREPROCESSING LEAKAGE — caught by the shuffled-target test")
print("=" * 72)
m, p = 400, 3000                                # wide data, no real signal
X_noise = rng.normal(size=(m, p))
y_noise = (rng.random(m) < 0.5).astype(int)

# WRONG: select the most correlated features using ALL the data, then split.
corrs = np.array([abs(np.corrcoef(X_noise[:, j], y_noise)[0, 1])
                  for j in range(p)])
top = np.argsort(-corrs)[:15]
Xs = X_noise[:, top]
w = fit_logistic(Xs[:m//2], y_noise[:m//2])
leaky_auc = auc(predict(Xs[m//2:], w), y_noise[m//2:])

# RIGHT: select inside the training half only.
tr_c = np.array([abs(np.corrcoef(X_noise[:m//2, j], y_noise[:m//2])[0, 1])
                 for j in range(p)])
top_tr = np.argsort(-tr_c)[:15]
w = fit_logistic(X_noise[:m//2][:, top_tr], y_noise[:m//2])
honest_auc = auc(predict(X_noise[m//2:][:, top_tr], w), y_noise[m//2:])

print(f"  the target is a coin flip and the features are pure noise.")
print(f"  select on ALL data, then split : AUC {leaky_auc:.3f}   <- fabricated")
print(f"  select inside train only       : AUC {honest_auc:.3f}   <- chance")
print(f"\n  eq. 28.5: a shuffled target must give AUC 0.5. The leaky procedure")
print(f"  scores {leaky_auc:.3f} on data with no relationship at all, which")
print(f"  proves the PIPELINE is leaking rather than any single feature.")
```

## 8. Practical Example

Here is class imbalance with the remedies compared honestly — including the one
that leaks.

```python {tier=A name=imbalance-remedies}
"""Class imbalance: why accuracy lies, and which remedy actually helps.
"""
import numpy as np

rng = np.random.default_rng(3)


def auc(scores, labels):
    order = np.argsort(scores)
    ranks = np.empty(len(scores), dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    pos, neg = labels.sum(), (1 - labels).sum()
    return (ranks[labels == 1].sum() - pos * (pos + 1) / 2) / (pos * neg)


def fit_logistic(X, y, weights=None, steps=600, lr=0.5):
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    sw = np.ones(len(y)) if weights is None else weights
    sw = sw / sw.mean()
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        w -= lr * (X.T @ (sw * (p - y)) / len(y))
    return w


def predict(X, w):
    X = np.column_stack([np.ones(len(X)), X])
    return 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))


def metrics(scores, y, thresh):
    pred = (scores >= thresh).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    return {"accuracy": (tp + tn) / len(y), "precision": prec,
            "recall": rec, "f1": f1}


# --- eq. 28.4: precision collapses with prevalence, model unchanged ---------
print("=" * 72)
print("the same model at different prevalences (eq. 28.4)")
print("=" * 72)
s, f = 0.90, 0.05
print(f"sensitivity {s}, false-positive rate {f} — FIXED\n")
print(f"{'prevalence':>12} {'precision':>11} {'accuracy':>10}")
for pi in (0.5, 0.1, 0.01, 0.001):
    prec = s * pi / (s * pi + f * (1 - pi))
    acc = s * pi + (1 - f) * (1 - pi)
    print(f"{pi:>12.1%} {prec:>11.1%} {acc:>10.1%}")
print("\nAccuracy RISES as the problem gets harder, because the majority")
print("baseline improves. Precision collapses. Only one of these is useful.")

# --- a realistically imbalanced problem --------------------------------------
n = 30_000
x1 = rng.normal(0, 1, n)
x2 = rng.normal(0, 1, n)
logit = -5.2 + 1.4 * x1 + 0.9 * x2
y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
X = np.column_stack([x1, x2])

split = int(0.7 * n)
Xtr, ytr, Xte, yte = X[:split], y[:split], X[split:], y[split:]
print(f"\npositive rate: {y.mean():.2%}  "
      f"({y.sum():,} positives in {n:,} rows)")

print("\n" + "=" * 72)
print("remedies compared")
print("=" * 72)
results = {}

# baseline
w = fit_logistic(Xtr, ytr)
results["none (0.5 threshold)"] = (predict(Xte, w), 0.5)

# threshold tuned on TRAIN to maximise F1 — no data change, cannot leak
tr_scores = predict(Xtr, w)
grid = np.quantile(tr_scores, np.linspace(0.5, 0.9999, 300))
best_t = max(grid, key=lambda t: metrics(tr_scores, ytr, t)["f1"])
results["threshold tuned"] = (predict(Xte, w), best_t)

# class weighting
weights = np.where(ytr == 1, (ytr == 0).sum() / max((ytr == 1).sum(), 1), 1.0)
w_cw = fit_logistic(Xtr, ytr, weights=weights)
results["class weighting"] = (predict(Xte, w_cw), 0.5)

# oversampling INSIDE the training fold — correct
pos_idx = np.where(ytr == 1)[0]
extra = rng.choice(pos_idx, size=(ytr == 0).sum() - len(pos_idx), replace=True)
idx_bal = np.concatenate([np.arange(len(ytr)), extra])
w_os = fit_logistic(Xtr[idx_bal], ytr[idx_bal])
results["oversample (in-fold)"] = (predict(Xte, w_os), 0.5)

print(f"{'remedy':<24} {'accuracy':>10} {'precision':>11} {'recall':>9} "
      f"{'F1':>8} {'AUC':>8}")
for name, (scores, t) in results.items():
    m = metrics(scores, yte, t)
    print(f"{name:<24} {m['accuracy']:>10.4f} {m['precision']:>11.3f} "
          f"{m['recall']:>9.3f} {m['f1']:>8.3f} {auc(scores, yte):>8.4f}")

print(f"\n{'always predict 0':<24} {1-yte.mean():>10.4f} "
      f"{0.0:>11.3f} {0.0:>9.3f} {0.0:>8.3f} {0.5:>8.4f}")
print("\nThe do-nothing baseline has the highest accuracy and is useless.")
print("Note the AUC barely moves across remedies — they change the operating")
print("point, not the ranking. Threshold tuning gets most of the benefit")
print("without touching the data.")

# --- eq. 28.3: oversampling BEFORE the split leaks --------------------------
print("\n" + "=" * 72)
print("oversampling before the split (eq. 28.3)")
print("=" * 72)


def knn_scores(Xtr, ytr, Xte, k=5):
    """A memorising model. With a linear model this leak is invisible, because
    duplicated rows only reweight the loss — they cannot be looked up."""
    out = np.empty(len(Xte))
    for start in range(0, len(Xte), 2000):
        block = Xte[start:start + 2000]
        d = ((block[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
        nn = np.argpartition(d, k, axis=1)[:, :k]
        out[start:start + 2000] = ytr[nn].mean(axis=1)
    return out


# Keep k modest so the demonstration is quick and the arithmetic is clear.
sub = rng.choice(n, 6000, replace=False)
Xs, ys = X[sub], y[sub]
pos_all = np.where(ys == 1)[0]
k_factor = 6
extra_all = rng.choice(pos_all, size=len(pos_all) * (k_factor - 1), replace=True)
idx_all = np.concatenate([np.arange(len(ys)), extra_all])
rng.shuffle(idx_all)

cut = int(0.7 * len(idx_all))
tr_idx, te_idx = idx_all[:cut], idx_all[cut:]
overlap = len(set(tr_idx.tolist()) & set(te_idx.tolist())) / len(set(te_idx.tolist()))

leaky = knn_scores(Xs[tr_idx], ys[tr_idx], Xs[te_idx])
honest = knn_scores(Xs[tr_idx], ys[tr_idx], Xte)

print(f"oversampling factor for the minority class : {k_factor}")
print(f"eq. 28.3 predicts {1 - 0.7**k_factor - 0.3**k_factor:.1%} of duplicated "
      f"rows appear on both sides")
print(f"measured overlap of distinct rows          : {overlap:.1%}")
print(f"\n{'evaluation':<34} {'AUC':>8}")
print(f"{'on the OVERSAMPLED test split':<34} {auc(leaky, ys[te_idx]):>8.4f}"
      f"   <- inflated")
print(f"{'on the untouched real test set':<34} {auc(honest, yte):>8.4f}"
      f"   <- the truth")
print(f"\noptimism: {auc(leaky, ys[te_idx]) - auc(honest, yte):+.4f}")
print("\nThe same model, evaluated two ways. Resampling before the split")
print("evaluates the model on rows it has literally already seen.")
print("\nNote this leak is invisible to a linear model, which cannot memorise")
print("a row — it appears with k-NN, trees and boosting, which can.")
```

## 9. Common Mistakes

**Including a feature filled in after the outcome.** Ask when each field is
written, not whether it correlates.

**Shuffling time-ordered data before splitting.** Use a temporal split.

**Splitting by row when entities repeat.** Split by entity.

**Fitting a scaler, imputer or encoder before splitting.** Fit inside the fold.

**Selecting features on the full dataset.** Selection is a fitted step.
{{sec:7-implementation}} shows it inventing an AUC of 0.68 from pure noise.

**Tuning and reporting on the same folds.** Use nested cross-validation.

**Resampling before splitting.** You end up testing on memorised rows — a 0.27
AUC inflation in {{sec:8-practical-example}}.

**Reporting accuracy on imbalanced data.** The trivial "always say no" model
usually wins.

**Trusting a suspiciously high score.** Investigate good results as hard as bad
ones.

**Balancing the training set and reading the outputs as probabilities.** The
model now assumes a prior of 50%. Recalibrate, or use the scores only for
ranking.

**Reaching for SMOTE before trying a threshold.** Threshold tuning is simpler,
cheaper, and cannot leak.

**Assuming a linear model will reveal these leaks.** Group leakage and
resampling leakage only show up with a model flexible enough to memorise. They
are invisible with logistic regression, but severe with k-NN, trees and boosting
— which are the models you will actually deploy.

## 10. Connection to Previous Chapters

{{ch:ds-feature-eng}} supplied the two most common routes for leakage — target
encoding and aggregates over the full dataset. It also supplied the fit/transform
discipline that prevents preprocessing leakage. {{ch:ds-experiments}} supplied
the randomisation-unit argument. That is group leakage in an experiment: the
same rule that the unit of assignment must be the unit of analysis.
{{ch:math-probability}} supplies the base-rate reasoning behind
{{eq:precision-from-bayes}}. {{ch:math-inference}} supplies the selection effect
that makes tuning on the reported folds too optimistic. {{ch:ds-cleaning}}
established fitting on training data only, which is the general form of the
preprocessing rule here. The audit in {{ch:ds-what-it-is}} found two of these
mechanisms in a real table before any model even existed.

Looking ahead: {{ch:ds-timeseries}} develops temporal validation fully,
including the gap that features correlated over time require.

Beyond Part III: {{ch:mle-splits}} formalises validation design.
{{ch:ml-metrics}} treats precision, recall and calibration properly.
{{ch:ev-framework}} builds a testing harness that runs these checks by default,
not only when someone asks. {{cite:kaufman2012}} is the reference treatment of
leakage. {{cite:chawla2002}} introduced SMOTE.

## 11. Exercises

**Beginner**

1. Define leakage in terms of what is available at prediction time.
2. Name the four mechanisms. Give an example of each.
3. Why is accuracy useless at a 0.1% positive rate?
4. Which validation scheme would you use for data with repeated patients?
5. A churn model has an AUC of 0.99. What is the first thing to suspect?

**Intermediate**

6. Use {{eq:precision-from-bayes}} to compute precision at 2% prevalence, with
   sensitivity 0.85 and false-positive rate 0.03.
7. Use {{eq:duplicate-split}} to compute the fraction of minority rows that
   appear on both sides when you oversample by 8 with a 75/25 split.
8. Explain why the shuffled-target test catches pipeline leakage that checking
   single features cannot.
9. A model uses `account_closed_date` to predict churn. Which mechanism is this,
   and how would you find it?
10. Why must feature selection sit inside cross-validation?
11. Explain why balancing the training data makes the output probabilities
    wrong.
12. Why did the group-leakage demonstration in {{sec:7-implementation}} need a
    nearest-neighbour model rather than logistic regression?

**Advanced**

13. Derive {{eq:precision-from-bayes}} from Bayes' theorem.
14. Derive {{eq:duplicate-split}}. Generalise it to any training fraction.
15. Explain nested cross-validation. Measure how optimistic the non-nested
    version is.
16. Design a leakage-detection suite that runs automatically in CI (continuous
    integration — the automatic checks run on every code change). Say what each
    check can and cannot catch.
17. SMOTE creates points between neighbouring minority rows. Describe a layout
    of features where this puts synthetic points in a region no real example
    occupies. Say what that does to the decision boundary.

**Implementation**

18. Implement grouped time-series cross-validation. Show that it prevents both
    leaks at once.
19. Implement the shuffled-target test as a reusable function. Run it on a
    pipeline of your own.
20. Reproduce {{sec:8-practical-example}} with SMOTE instead of random
    oversampling. Compare the inflation.
21. Build a feature-availability audit. Given a table with a "populated-at"
    timestamp for each field, report which fields are written after the
    prediction point.

**Reasoning**

22. Leakage produces exactly the result everyone wants. What team practice would
    make it more likely to be caught, and what would that practice cost?
23. Threshold tuning often does as well as resampling. So why do tutorials
    recommend resampling first?

## 12. Chapter Summary

Leakage is information available during training that will not be available at
prediction time. It gives excellent validation scores but baseline performance
in production. The gap is often wrongly blamed on drift.

There are four mechanisms. Target leakage comes from features that are results
of the outcome. Temporal leakage comes from training on the future. Group leakage
comes from the same entity appearing on both sides of a split. Preprocessing
leakage comes from any transformation fitted before splitting.

Leakage is hard to catch because every step looks sensible, nothing crashes, and
the result gets rewarded. The strongest signal is a score that is too good.
Treat implausible results as bugs, and investigate them as urgently as failures.

Your validation scheme must copy deployment. Use grouped splits for repeated
entities, temporal splits for ordered data, both together in the common case,
and nested cross-validation when tuning and reporting use the same data.

The shuffled-target test is the strictest check there is. With a shuffled target,
any honest pipeline must score at chance. So above-chance performance proves the
*procedure* leaks, whatever the individual features are. That is why it catches
preprocessing and selection leakage that checking features cannot.

Two of these leaks need a model that can memorise. Group leakage and
resampling-before-splitting are invisible to a linear model, but severe with
nearest neighbours, trees and boosting. So a pipeline checked with logistic
regression can hide a leak that appears the moment you fit the real model.

With imbalanced classes, accuracy is dominated by the majority class. Precision
depends on prevalence, while sensitivity and specificity do not. So the same
model can be excellent at 50% prevalence and useless at 0.1%. That is why a
detector tested on a balanced sample disappoints on live traffic.

Resampling must happen inside the training fold. Oversampling before the split
puts copies of the same row on both sides, so the model is tested on data it
memorised. Threshold tuning is simpler, changes no data, cannot leak, and often
matches or beats every resampling scheme.
