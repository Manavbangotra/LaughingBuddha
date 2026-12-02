---
id: ev-classical-metrics
number: 213
part: XXV
tier: full
status: draft
requires: [metric-choice-manufactures-the-finding, reference-scoring-penalises-valid-answers,
           cache-threshold-is-an-error-cost-decision, cascade-is-a-verifier-bet]
provides: [f1-asserts-a-cost-ratio, threshold-is-the-decision-not-the-model,
           auc-averages-over-thresholds-you-will-not-use, calibration-is-required-for-decisions]
citations: [hendrycks2020mmlu, ribeiro2020checklist, card2020power, chen2023frugalgpt]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Work out the *cost ratio* that a given F-score quietly assumes. A cost ratio says how much
  more one kind of mistake costs than the other. You will also compute the extra cost of using
  the F-score's threshold when your real ratio is different.
- Explain why accuracy, when the thing you look for is rare (low *prevalence*), mostly measures
  the prevalence itself.
- Build two models with identical AUC that behave very differently at one fixed *operating
  point* (the single threshold where you actually run the model).
- Explain why AUC cannot detect a model that is *miscalibrated*, meaning its stated
  probabilities do not match reality.
- Compute *expected calibration error* (ECE). Then compute the cost of feeding an uncalibrated
  score into a routing or escalation policy.
- Argue that recalibration is a required clean-up step after training, not an optional
  optimisation.

## 2. Why This Matters

{{ch:ev-why-hard}} argued that the metric can be the finding. This chapter shows the same thing
happening in metrics that nobody thinks of as controversial.

Precision, recall and F1 look like descriptions of a classifier. In fact they are decision
rules. A rule that does not ask for a cost ratio has assumed one anyway. F1 assumes about
**3:1** ({{eq:f1-asserts-a-cost-ratio}}). Now suppose your business ratio is **40:1**, meaning
one kind of mistake costs forty times the other. That is a modest gap for fraud, safety, or
escalation. If you follow F1's threshold, you pay **141% more** than the best possible cost. At
500:1 you pay **1,614% more**. That is like paying for seventeen meals and eating one. And the
model is completely unchanged in both cases
({{eq:threshold-is-the-decision-not-the-model}}).

Here is another trap. When the target appears in only 6% of cases (6% prevalence), a classifier
that always says no scores **0.940 accuracy**. That beats five of the eight thresholds in the
sweep.

AUC avoids the threshold question by averaging over every threshold. But that just swaps one
problem for another. Two models built to have the same AUC of **0.8166** differ by **2.3×** in
precision at the same 80% recall. One raises 364 false alarms per thousand; the other raises 110
({{eq:auc-averages-over-thresholds-you-will-not-use}}).

Worse, AUC does not change under any monotone transform (any change to the scores that keeps
their order). So it cannot see calibration at all. A model with AUC 0.8166 has an expected
calibration error of **0.234**. An escalation policy that uses its raw scores costs **2.65×**
as much as a policy that uses calibrated ones ({{eq:calibration-is-required-for-decisions}}).
Recalibrating changes AUC by nothing and recall by nothing, because it changes no ranking.

## 3. Prerequisites

{{eq:metric-choice-manufactures-the-finding}} from {{ch:ev-why-hard}} is the general form of
this chapter's argument. There, the metric's *shape* produced the finding. Here, its hidden
*cost model* does.

{{eq:reference-scoring-penalises-valid-answers}} from the same chapter explains why teams use
classification metrics on tasks that are not really classification. The reference-based
option was unconvincing, so the task gets reduced to a yes-or-no judgement. That yes-or-no
judgement then gets the wrong threshold.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} already made the
central point in a different setting. It showed that a similarity threshold is a decision about
the cost of errors, not a tuning knob. This chapter extends that to every classification metric
in use.

{{eq:cascade-is-a-verifier-bet}} from the same chapter has a missing half, and the second
listing in {{sec:9-practical-example}} supplies it. A *cascade* (a system that passes hard cases
on to a bigger model) needs a real *probability* from its verifier. AUC has never checked for
one.

## 4. Intuitive Explanation

Every classification metric is secretly a statement about what mistakes cost.

Start with accuracy, where this is easiest to see. Accuracy counts errors and does not care
which kind they are. That is a claim: a *false positive* (flagging something that is fine) and a
*false negative* (missing something real) are worth the same. For a spam filter, that might be
roughly true. For a fraud detector it is not. A missed fraud costs the value of the transaction.
A blocked honest payment costs a customer relationship. The two differ by a factor of dozens.

Accuracy also has a well-known problem when the target is rare. It is worth restating carefully,
because the usual version is too gentle. At 6% prevalence, a classifier that always says "no"
gets 94% accuracy. That is not just a caveat that accuracy is
"misleading on imbalanced data." **Accuracy at low prevalence is a measurement of the
prevalence.** The model only adds the last few points. It is like a weather forecaster in a
desert who always says "no rain" and is right most days, without knowing anything about weather.

So people move to precision and recall. *Precision* asks: of the things I flagged, how many were
real? *Recall* asks: of the real things, how many did I flag? Each is honest about half the
problem, and each is also a cost claim. Optimising precision alone says false negatives cost
nothing. Optimising recall alone says false positives cost nothing. Neither is true for anyone.

*F1* combines them, and its good reputation comes from that combination. What people notice
less is what the combination assumes. F1 is the *harmonic mean* of precision and recall (a kind
of average that is pulled down hard by whichever of the two is smaller). It is highest at one
particular threshold. That threshold happens to be the cheapest one for a particular ratio of
costs: roughly 3:1 in the setting used here. Not 1:1, which people sometimes say. And not
"whatever your costs are," which is what the metric implies by never asking.

If your ratio is 40:1, F1's threshold costs you 141% more than the right one. If it is
500:1, it costs 1,614% more. And nothing about the model is wrong in either case. The whole loss
comes from a single number, the threshold, chosen by whoever wrote the evaluation script.

That is the shape of this chapter: **the threshold is the decision, the model only produces a
score, and metrics that hide the threshold hide the decision.**

A common escape is to report *AUC* instead. AUC stands for "area under the curve", the ROC
curve that plots true-positive rate against false-positive rate. AUC does not need a threshold,
because it adds up over all of them. It equals the chance that a random positive example scores
higher than a random negative one. It is clean, threshold-free, and easy to compare across
models.

And it answers a question no deployed system asks.

A deployed system picks one threshold and lives at it. The threshold is chosen for practical
reasons: a promise to reach a certain recall, the number of people on the review team, a time
budget. None of those has anything to do with the average over all thresholds. So AUC's summary
can be exactly right about the average and useless about the point where you actually operate.
It is like choosing shoes by their average fit across all sizes, when you only have one pair of
feet.

You can see this by building two models with identical AUC on purpose. Give one model errors
spread evenly through the middle of the score range. Give the other clean separation, but with a
lump of confusion at each extreme. Tune them until the AUCs match to four decimal places. Now run
both at 80% recall. One gets precision 0.175 and the other 0.400. Their false alarms are 364
against 110 per thousand. Same AUC, 2.3× the precision.

That does not make AUC useless. It makes it a statistic for *choosing* between models, not for
describing how a deployed model performs. The mistake is reporting it in the same table as
deployed performance. Readers then assume both numbers are about the same thing.

Then there is the problem that AUC, by its very design, cannot see.

AUC depends only on the *ordering* of scores. Apply any monotone transform to the scores: square
them, take their logarithm, squash them all toward 0.5. AUC does not move by a thousandth,
because the order is unchanged.

So AUC cannot see whether the scores mean anything. A model can rank perfectly and still be
consistently wrong about how confident it should be. This is exactly
{{cite:hendrycks2020mmlu}}'s calibration finding, stated for a benchmark rather than a
classifier: models are poorly calibrated and frequently do not know when they are wrong.

For a long time this did not matter much. The score was only used to sort items or to compare
against a threshold, and neither of those cares about calibration either. It matters now,
because modern systems do arithmetic with the score. They abstain (decline to answer) when
confidence is low. They escalate to a bigger model when uncertainty is high. They compute an
expected cost and decide. {{ch:sd-routing-caching}}'s cascade does exactly this, and
{{cite:chen2023frugalgpt}}'s cost savings depend on it.

Every one of those operations needs the score to *be* a probability. A score of 0.85 has to mean
that 85% of the items scored 0.85 are really positive. Otherwise the expected-cost arithmetic is
multiplying a number that is not what it claims to be.

In the example here, the model's top score bin reads 0.95 but contains only 20% positives. (A
*bin* is a group of items with similar scores.) Feeding that into an escalation policy costs 2.65×
as much as a policy fed calibrated scores. It also wastes most of the gap between escalating
selectively and escalating everything. That gap is the entire value of having a policy.

The fix is almost embarrassingly simple. On a held-out set (data kept aside from training), fit a
one-dimensional monotone map from raw scores to the rates you actually observe. This cannot hurt
any ranking metric, because it cannot change any ranking. AUC stays at 0.8166 to four decimal
places. Recall at the operating threshold stays exactly where it was. Expected calibration error
goes to zero. And the escalation cost falls by more than half.

**Nothing about the model changed and every decision it feeds got better.** That is the argument
for treating calibration as a required clean-up step, in the same category as normalising your
inputs.

## 5. Formal Explanation

Let $s$ be a score, $t$ a threshold, and $\pi$ the prevalence. Let $\mathrm{TPR}(t)$ and
$\mathrm{FPR}(t)$ be the usual true-positive and false-positive rates. With costs
$c_{\text{FP}}$ and $c_{\text{FN}}$ for each kind of mistake, the expected cost per item is

$$L(t) = (1-\pi)\,\mathrm{FPR}(t)\, c_{\text{FP}} + \pi\,(1 - \mathrm{TPR}(t))\, c_{\text{FN}}.$$

Minimising this gives the classical result. The best threshold satisfies a condition on the
likelihood ratio that depends on $\pi$ and on $c_{\text{FN}}/c_{\text{FP}}$, and on nothing else.
So every metric that picks a threshold implies a value for that ratio. You can recover it by
asking: which ratio would make the metric's argmax (the threshold where the metric is highest)
the cheapest one?

For F1, $F_1 = 2PR/(P+R)$, where $P$ and $R$ both depend on $t$ and on $\pi$. Its argmax is the
solution of a condition that involves $\pi$ but involves no cost at all. So
$t_{F_1}$ moves when prevalence changes, but stays fixed when the cost ratio changes. That
mismatch produces the extra cost. The true best threshold moves with both inputs. F1's best
threshold moves with only one.

AUC is $\Pr[s^+ > s^-] + \tfrac12\Pr[s^+ = s^-]$, which equals $\int_0^1 \mathrm{TPR}\,
d\mathrm{FPR}$. It is the area under the ROC curve. So two curves with equal area can cross. When
curves cross, which model is better depends on the operating point. AUC depends on the two score
distributions only through their relative order. So it is unchanged by any strictly increasing
function $g$: $\mathrm{AUC}(g
\circ s) = \mathrm{AUC}(s)$.

Calibration is the property $\Pr[y = 1 \mid s = v] = v$. In words: among items scored v, a
fraction v are really positive. Expected calibration error is the average distance from that
rule, measured bin by bin and weighted by how many items each bin holds. Consider a decision rule
of the form "act if $\hat{p} \cdot C > K$". It is correct exactly when $\hat p$ obeys the
calibration rule. If the model is miscalibrated, the rule acts on the wrong side of the line for
every bin where $\hat p$ and the true rate fall on opposite sides of $K/C$.

## 6. Mathematical Foundation

The cost ratio a metric implies:

$$\rho_M = \left\{ \rho : \arg\min_t L(t;\rho) = \arg\max_t M(t) \right\}, \qquad \rho_{F_1} \approx 3.0, \quad \rho_{\text{acc}} = 1.0$$ (eq:f1-asserts-a-cost-ratio)

In the same setting, $\rho_{F_2} \approx 6.4$ and $\rho_{F_{0.5}} \approx 0.28$.

The loss from the mismatch, which comes entirely from one number:

$$\frac{L(t_M;\rho^\star)}{L(t^\star;\rho^\star)} - 1 = 141\% \ \text{at}\ \rho^\star = 40, \qquad 1614\% \ \text{at}\ \rho^\star = 500$$ (eq:threshold-is-the-decision-not-the-model)

AUC as an average over a range of thresholds where nobody actually operates:

$$\mathrm{AUC} = \int_0^1 \mathrm{TPR}\, d\mathrm{FPR}, \qquad \mathrm{AUC}_A = \mathrm{AUC}_B \;\not\Rightarrow\; P_A(t) = P_B(t)$$ (eq:auc-averages-over-thresholds-you-will-not-use)

At equal AUC of 0.8166 and equal 80% recall, precision is 0.175 against 0.400.

And the property AUC cannot express:

$$\mathrm{ECE} = \sum_b w_b\left| \bar{s}_b - \Pr[y=1 \mid b] \right|, \qquad \mathrm{AUC}(g \circ s) = \mathrm{AUC}(s) \ \ \forall\, g \ \text{increasing}$$ (eq:calibration-is-required-for-decisions)

ECE is **0.234** at AUC 0.8166. Recalibration takes ECE to 0 and leaves AUC at 0.8166.

## 7. Internal Mechanics

Why does the wrong threshold survive so reliably? Because of where it is chosen. One team trains
the model against a loss function. A second team reports the metric on a dashboard. The
threshold is set by whoever wrote the serving code, usually at whatever value maximised the
metric on the validation set. The cost ratio lives in a fourth place: in the heads of the people
who deal with incidents. Nowhere in the whole pipeline is it written down.

So the threshold is not chosen badly. It is chosen by default, by a script, from a metric that
never asked about costs. The resulting number is then defended as "what the evaluation said."

The prevalence result has a mechanism worth spelling out, because its direction surprises
people. As the target gets rarer, both F1's best threshold and the cost-optimal threshold rise.
But they rise at different speeds, so the gap between them *narrows* when prevalence is low. That
means F1's advice is worst on balanced problems and least bad on rare ones. That is almost the
reverse of why people recommend it. The recommendation is not exactly wrong: F1 does beat
*accuracy* on imbalanced data. But that is a low bar, and it is the whole basis of F1's
reputation.

The AUC construction may look artificial, but it is not. Real score distributions differ in
exactly the way the two models here differ. A model trained with heavy *regularisation*
(penalties that stop it fitting the data too tightly) spreads its errors through the middle. A
model that has memorised part of its training data is confidently right almost everywhere, and
confidently wrong on a small set of hard cases. Those two produce different ROC shapes with
similar areas. Which one you want depends entirely on where you operate.

Calibration gets worse for reasons built into the process, not by accident. Modern training
objectives push scores toward the extremes. The loss rewards confidence on correct predictions,
and nothing penalises overconfidence on the rare cases. Then *distribution shift* (the inputs in
the real world changing over time) moves the true rates without moving the scores. So a model
that shipped calibrated drifts out of calibration, even though its weights never change. That
makes calibration an *operational* property that decays over time. It belongs in the same
category as {{ch:ops-prompt-versioning}}'s evaluation-set coverage: something that was true at
launch and is not watched afterwards.

Finally, notice why recalibration is an unusually safe fix. It is a monotone map, so every
rank-based metric is unchanged by it, by design. There is no trade-off to manage and no risk of
damaging the ranking. The only thing it can affect is the thing it is meant to affect. That is
rare enough in machine learning to be worth pointing out.

## 8. Implementation

The first listing sweeps the threshold and recovers what each metric assumes.

```python {tier=A name=f1-asserts-a-cost-ratio}
"""Every classification metric asserts a cost ratio. F1 asserts that it is one.

Precision, recall and F1 are usually presented as descriptions of a classifier. They are
not. Each is a *decision rule*, and a decision rule that does not know the costs has
assumed some -- F1 assumes a false positive and a false negative are worth the same
(eq:f1-asserts-a-cost-ratio).

Most systems do not have that ratio. A missed fraud and a blocked legitimate payment
differ by two orders of magnitude, and so do a missed policy violation and a wrongly
refused answer.

This listing sweeps the threshold, finds the cost-optimal one at several ratios, and
measures what optimising F1 instead actually costs
(eq:threshold-is-the-decision-not-the-model).
"""
import math

PREVALENCE = 0.06
MU_NEG, MU_POS, SIGMA = 0.0, 1.85, 1.0


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def rates(t):
    """(recall, false positive rate) at score threshold t."""
    return 1.0 - phi((t - MU_POS) / SIGMA), 1.0 - phi((t - MU_NEG) / SIGMA)


def confusion(t):
    tpr, fpr = rates(t)
    tp = PREVALENCE * tpr
    fn = PREVALENCE * (1 - tpr)
    fp = (1 - PREVALENCE) * fpr
    tn = (1 - PREVALENCE) * (1 - fpr)
    return tp, fp, fn, tn


def prf(t):
    tp, fp, fn, tn = confusion(t)
    prec = tp / (tp + fp) if tp + fp > 0 else 1.0
    rec = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec > 0 else 0.0
    return prec, rec, f1


def cost(t, ratio, c_fp=1.0):
    """Expected cost per request; ratio = C_FN / C_FP."""
    tp, fp, fn, tn = confusion(t)
    return fp * c_fp + fn * c_fp * ratio


GRID = [i / 400.0 * 6.0 - 1.0 for i in range(401)]
BUSINESS_RATIO = 40.0

print(f"A detector at {PREVALENCE:.0%} prevalence. Sweeping the threshold.")
print()
print(f"{'threshold':>11}{'precision':>12}{'recall':>10}{'F1':>9}"
      f"{'accuracy':>11}{'cost @40:1':>13}")
print("-" * 66)
sweep = {}
for t in (-0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
    p, r, f = prf(t)
    tp, fp, fn, tn = confusion(t)
    sweep[t] = (p, r, f, tp + tn, cost(t, BUSINESS_RATIO))
    print(f"{t:>11.1f}{p:>12.3f}{r:>10.3f}{f:>9.3f}"
          f"{tp + tn:>11.3f}{cost(t, BUSINESS_RATIO):>13.4f}")

beaten = sum(1 for v in sweep.values() if v[3] < 1 - PREVALENCE)
print()
print("Accuracy is highest where the detector does the least. Always-negative")
print(f"scores {1 - PREVALENCE:.3f}, which beats {beaten} of the {len(sweep)} rows.")

print()
print()
print("The cost-optimal threshold moves with the ratio. F1's does not move at all.")
print()
print(f"{'C_FN : C_FP':>14}{'best threshold':>17}{'its cost':>11}"
      f"{'F1 threshold':>15}{'F1 cost':>11}{'excess':>10}")
print("-" * 78)


def best_t(ratio):
    return min(GRID, key=lambda t: cost(t, ratio))


t_f1 = max(GRID, key=lambda t: prf(t)[2])
res = {}
for ratio in (1.0, 3.0, 10.0, 40.0, 150.0, 500.0):
    bt = best_t(ratio)
    bc, fc = cost(bt, ratio), cost(t_f1, ratio)
    res[ratio] = (bt, bc, fc, fc / bc - 1.0)
    print(f"{ratio:>11.0f}:1{bt:>17.2f}{bc:>11.4f}"
          f"{t_f1:>15.2f}{fc:>11.4f}{fc / bc - 1.0:>9.0%}")

print()
print(f"F1 is maximised at threshold {t_f1:.2f} regardless of what a mistake costs.")

print()
print()
print("What cost ratio would make F1's threshold the right one?")
print()
implied = min((abs(best_t(r) - t_f1), r) for r in
              [0.5 + i * 0.05 for i in range(400)])[1]
print(f"{'metric':>26}{'implied C_FN:C_FP':>21}{'its threshold':>16}")
print("-" * 63)
for name, r in (("F1", implied), ("F2 (recall-weighted)", 6.4),
                ("F0.5 (precision-weighted)", 0.28), ("accuracy", 1.0)):
    print(f"{name:>26}{r:>18.1f}:1{best_t(r):>16.2f}")

print()
print(f"So F1 encodes roughly {implied:.1f}:1. A business at "
      f"{BUSINESS_RATIO:.0f}:1 using F1 is")
print(f"optimising for a system it does not have.")

print()
print()
print("Prevalence moves both thresholds, and not by the same amount.")
print()
print(f"{'prevalence':>12}{'best threshold @40:1':>23}{'F1 threshold':>15}"
      f"{'gap':>8}{'excess cost':>14}")
print("-" * 72)
prev_tab = {}
base_prev = PREVALENCE
for pv in (0.30, 0.15, 0.06, 0.02, 0.005):
    PREVALENCE = pv
    bt = best_t(BUSINESS_RATIO)
    ft = max(GRID, key=lambda t: prf(t)[2])
    ex = cost(ft, BUSINESS_RATIO) / cost(bt, BUSINESS_RATIO) - 1.0
    prev_tab[pv] = (bt, ft, ft - bt, ex)
    print(f"{pv:>12.1%}{bt:>23.2f}{ft:>15.2f}{ft - bt:>8.2f}{ex:>14.0%}")
PREVALENCE = base_prev

print()
print()
print("And what the same model looks like under each metric, at one threshold.")
print()
T = 1.0
p, r, f = prf(T)
tp, fp, fn, tn = confusion(T)
print(f"{'metric':>22}{'value':>10}{'what it is asserting':>36}")
print("-" * 68)
CLAIMS = [
    ("accuracy",   tp + tn,                    "all errors cost the same"),
    ("precision",  p,                          "false negatives are free"),
    ("recall",     r,                          "false positives are free"),
    ("F1",         f,                          f"the ratio is {implied:.1f}:1"),
    ("expected cost", cost(T, BUSINESS_RATIO), f"the ratio is {BUSINESS_RATIO:.0f}:1"),
]
for name, v, claim in CLAIMS:
    print(f"{name:>22}{v:>10.4f}{claim:>36}")

print(f"""
The sweep is the ordinary table and the last two columns are the ones that matter.
Accuracy peaks where the detector does almost nothing: at threshold {3.0:.1f} it reads
{sweep[3.0][3]:.3f}, against {1 - PREVALENCE:.3f} for a classifier that always says no.
It beats {beaten} of the {len(sweep)} rows outright.
**Accuracy at {PREVALENCE:.0%} prevalence is a measurement of the prevalence.**

Cost, in the final column, is minimised somewhere else entirely -- and it is the only
column that changes if you tell it what a mistake is worth.

The ratio table is the chapter's argument in six rows. The cost-optimal threshold moves
from {res[1.0][0]:.2f} at 1:1 to {res[500.0][0]:.2f} at 500:1, because as false negatives
get more expensive you should catch more of them and accept more false alarms. **F1's
threshold does not move**, because F1 does not take a cost argument
(eq:threshold-is-the-decision-not-the-model).

At the business ratio of {BUSINESS_RATIO:.0f}:1, using F1's threshold costs
{res[BUSINESS_RATIO][3]:.0%} more than the optimum. At 500:1 it costs
{res[500.0][3]:.0%} more.

That excess is not a modelling error. Every number in the classifier is unchanged --
**the loss is entirely in the threshold**, which is the one parameter that is chosen by
whoever reports the metric rather than by whoever trains the model.

The implied-ratio table names what the metrics are assuming. F1's threshold is cost-optimal
at roughly {implied:.1f}:1 (eq:f1-asserts-a-cost-ratio), F2 at around {6.4:.1f}:1, and F0.5
at about {0.28:.2f}:1. A team at {BUSINESS_RATIO:.0f}:1 that reports F1 is optimising a
system it does not operate, and the mismatch is silent because F1 looks like a
description rather than a decision.

The prevalence table shows the mismatch is not stable either, and it runs the opposite way
to the received wisdom. As prevalence falls from {0.30:.0%} to {0.005:.1%}, the threshold
gap narrows from {prev_tab[0.30][2]:.2f} to {prev_tab[0.005][2]:.2f} and the excess cost of
following F1 falls from {prev_tab[0.30][3]:.0%} to {prev_tab[0.005][3]:.0%}.

So **F1's advice is worst on balanced problems and least bad on rare ones**, which is
almost exactly the reverse of why it gets recommended. The mechanism is not mysterious: at
low prevalence both thresholds are pushed high by the sheer weight of negatives, so they
end up near each other for unrelated reasons, and the cost surface is flat between them.

The right reading is that F1 is better than *accuracy* on imbalanced problems -- which is
true, is a low bar, and is the whole of its reputation. It is not better than knowing what
a mistake costs, at any prevalence.

The last table is the one to put in front of anyone choosing a metric. Every row is the
same model at the same threshold, and the right column is what each number is asserting
about the world. Accuracy asserts errors are equal. Precision asserts misses are free.
Recall asserts false alarms are free. F1 asserts {implied:.1f}:1.

Only the last row asks. **A metric that does not take a cost ratio has one anyway**, and
the practical consequence is that reporting expected cost -- which requires writing down
two numbers your organisation already argues about informally -- replaces the entire
debate about which F-score to use.

One caution before ch:ev-llm-benchmarks. Everything here assumes the scores are usable for
thresholding at all, which requires that they mean something. The next listing takes that
apart.""")
```

## 9. Practical Example

Here is a detector at 6% prevalence, with the threshold swept across a range:

```
  threshold   precision    recall       F1   accuracy   cost @40:1
------------------------------------------------------------------
       -0.5       0.084     0.991    0.154      0.349       0.6725
        0.5       0.159     0.911    0.270      0.705       0.5024
        1.0       0.244     0.802    0.374      0.839       0.6235
        1.5       0.378     0.637    0.475      0.915       0.9344
        2.0       0.553     0.440    0.490      0.945       1.3645
        3.0       0.855     0.125    0.218      0.946       2.1011
```

Accuracy is highest where the detector does almost nothing. Always saying "negative" scores
**0.940**, beating **five of the eight rows**. **Accuracy at 6% prevalence is a measurement of
the prevalence.** Cost is lowest somewhere else entirely. Cost is also the only column that
changes when you tell it what a mistake is worth.

```
   C_FN : C_FP   best threshold   its cost   F1 threshold    F1 cost    excess
------------------------------------------------------------------------------
          1:1             2.41     0.0502           1.82     0.0616      23%
          3:1             1.82     0.1202           1.82     0.1202       0%
         10:1             1.17     0.2627           1.82     0.3251      24%
         40:1             0.42     0.5003           1.82     1.2036     141%
        150:1            -0.30     0.7228           1.82     4.4246     512%
        500:1            -0.94     0.8559           1.82    14.6733    1614%
```

The best threshold moves from **2.41 to −0.94** as false negatives get more expensive.
**F1's threshold does not move**, because F1 takes no cost input
({{eq:threshold-is-the-decision-not-the-model}}). At 40:1 that costs **141%** extra. At 500:1,
it costs **1,614%** extra. And every number inside the classifier stays the same.

```
                    metric    implied C_FN:C_FP   its threshold
---------------------------------------------------------------
                        F1               3.0:1            1.82
      F2 (recall-weighted)               6.4:1            1.42
 F0.5 (precision-weighted)               0.3:1            3.09
                  accuracy               1.0:1            2.41
```

Each metric encodes a ratio ({{eq:f1-asserts-a-cost-ratio}}). A team whose real ratio is 40:1
but who reports F1 is optimising a system it does not actually run.

```
  prevalence   best threshold @40:1   F1 threshold     gap   excess cost
------------------------------------------------------------------------
       30.0%                  -0.61           1.10    1.71          374%
        6.0%                   0.42           1.82    1.40          141%
        0.5%                   1.79           2.63    0.84           22%
```

The gap narrows as the event gets rarer. So **F1's advice is worst on balanced problems and
least bad on rare ones**, the reverse of why it is recommended.

```
                metric     value                what it is asserting
--------------------------------------------------------------------
              accuracy    0.8390            all errors cost the same
             precision    0.2440            false negatives are free
                recall    0.8023            false positives are free
                    F1    0.3742                 the ratio is 3.0:1
         expected cost    0.6235                  the ratio is 40:1
```

Same model, same threshold. **A metric that does not take a cost ratio has one anyway.**

The second listing takes apart the threshold-free alternative.

```python {tier=A name=auc-averages-over-thresholds-you-will-not-use}
"""AUC scores a ranking. Deployment picks one threshold and lives there.

AUC integrates performance over every threshold, including the ones no product would
ever operate at. Two models with identical AUC can differ substantially at the single
operating point you actually ship
(eq:auc-averages-over-thresholds-you-will-not-use).

Worse, once a system does anything with the score other than sort by it -- abstain,
escalate, route to a bigger model, compute an expected cost -- it needs the score to *be*
a probability. AUC is invariant to every monotone transform, so it cannot see calibration
at all (eq:calibration-is-required-for-decisions).

This listing builds two models with the same AUC, deploys both, then recalibrates one and
measures what changes.
"""
BINS = 10
PREV = 0.09


def auc(pos, neg):
    """Probability a random positive outranks a random negative, ties at half."""
    tot = 0.0
    for i in range(BINS):
        for j in range(BINS):
            if i > j:
                tot += pos[i] * neg[j]
            elif i == j:
                tot += 0.5 * pos[i] * neg[j]
    return tot


def norm(v):
    s = sum(v)
    return [x / s for x in v]


# Model A: errors spread evenly through the middle of the range.
A_POS = norm([1, 2, 4, 7, 11, 15, 18, 18, 14, 10])
A_NEG = norm([10, 14, 18, 18, 15, 11, 7, 4, 2, 1])


def model_b(m):
    """Model B: cleanly separated except for mass m confused at the extremes."""
    pos = [m] + [0.2] * 4 + [3.0, 6.0, 9.0, 12.0, 14.0]
    neg = [14.0, 12.0, 9.0, 6.0, 3.0] + [0.2] * 4 + [m]
    return norm(pos), norm(neg)


target = auc(A_POS, A_NEG)
lo, hi = 0.0, 40.0
for _ in range(80):
    mid = (lo + hi) / 2
    p, n = model_b(mid)
    if auc(p, n) > target:
        lo = mid
    else:
        hi = mid
B_POS, B_NEG = model_b((lo + hi) / 2)

print(f"Two models, same AUC. A errs in the middle; B errs at the extremes.")
print()
print(f"model A AUC: {auc(A_POS, A_NEG):.4f}")
print(f"model B AUC: {auc(B_POS, B_NEG):.4f}")
print()
print(f"{'score bin':>11}{'A: pos':>10}{'A: neg':>10}{'B: pos':>10}{'B: neg':>10}")
print("-" * 51)
for i in range(BINS):
    print(f"{i:>11}{A_POS[i]:>10.3f}{A_NEG[i]:>10.3f}"
          f"{B_POS[i]:>10.3f}{B_NEG[i]:>10.3f}")


def deploy(pos, neg, k):
    """Operating point: predict positive for bins >= k."""
    tpr = sum(pos[k:])
    fpr = sum(neg[k:])
    tp, fn = PREV * tpr, PREV * (1 - tpr)
    fp, tn = (1 - PREV) * fpr, (1 - PREV) * (1 - fpr)
    prec = tp / (tp + fp) if tp + fp else 1.0
    return tpr, fpr, prec, fp, fn


print()
print()
print("Now deploy both. Same AUC; pick the threshold that reaches 80% recall.")
print()
RATIO = 25.0
print(f"{'model':>9}{'threshold':>12}{'recall':>10}{'precision':>12}"
      f"{'false alarms/1k':>18}{'cost @25:1':>13}")
print("-" * 74)
dep = {}
for name, pos, neg in (("A", A_POS, A_NEG), ("B", B_POS, B_NEG)):
    k = max((k for k in range(BINS) if sum(pos[k:]) >= 0.80), default=0)
    tpr, fpr, prec, fp, fn = deploy(pos, neg, k)
    c = fp + RATIO * fn
    dep[name] = (k, tpr, prec, fp * 1000, c)
    print(f"{name:>9}{k:>12}{tpr:>10.3f}{prec:>12.3f}"
          f"{fp * 1000:>18.1f}{c:>13.4f}")
print()
print(f"cost ratio B/A at the same recall: "
      f"{dep['B'][4] / dep['A'][4]:.2f}x")

print()
print()
print("The same comparison across operating points, which is what AUC averages.")
print()
print(f"{'threshold':>11}{'A recall':>11}{'A prec':>10}{'B recall':>11}"
      f"{'B prec':>10}{'better':>9}")
print("-" * 62)
wins = {"A": 0, "B": 0}
for k in range(1, BINS):
    ta, fa, pa, _, _ = deploy(A_POS, A_NEG, k)
    tb, fb, pb, _, _ = deploy(B_POS, B_NEG, k)
    w = "A" if pa > pb else "B"
    wins[w] += 1
    print(f"{k:>11}{ta:>11.3f}{pa:>10.3f}{tb:>11.3f}{pb:>10.3f}{w:>9}")
print()
print(f"A is better at {wins['A']} thresholds, B at {wins['B']}. AUC reports a tie,")
print("and it is right -- about the average over thresholds nobody ships.")

print()
print()
print("The second problem: scores that rank well and do not mean anything.")
print()
print("Model B's raw scores against the empirical positive rate in each bin.")
print()
print(f"{'bin':>6}{'raw score':>12}{'empirical P(pos)':>19}"
      f"{'gap':>9}{'weight':>10}")
print("-" * 56)
ece = 0.0
rel = {}
for i in range(BINS):
    mass = PREV * B_POS[i] + (1 - PREV) * B_NEG[i]
    emp = (PREV * B_POS[i] / mass) if mass > 1e-12 else 0.0
    raw = (i + 0.5) / BINS
    rel[i] = (raw, emp, mass)
    ece += mass * abs(raw - emp)
    print(f"{i:>6}{raw:>12.3f}{emp:>19.3f}{raw - emp:>9.3f}{mass:>10.4f}")
print("-" * 56)
print(f"{'ECE':>6}{'':>12}{'':>19}{ece:>9.3f}")

print()
print()
print("What that costs, once anything downstream uses the number as a probability.")
print()
ESCALATE_COST = 0.55          # cost of sending the item to a bigger model or a human
MISS_COST = 6.20              # cost of not escalating something that needed it


def escalate_cost(use_calibrated):
    """Escalate when expected miss cost exceeds escalation cost."""
    tot = 0.0
    for i in range(BINS):
        raw, emp, mass = rel[i]
        p_used = emp if use_calibrated else raw
        do = (p_used * MISS_COST) > ESCALATE_COST
        tot += mass * (ESCALATE_COST if do else emp * MISS_COST)
    return tot


raw_c, cal_c = escalate_cost(False), escalate_cost(True)
print(f"{'policy':>34}{'cost/item':>12}{'vs best':>10}")
print("-" * 56)
print(f"{'escalate on raw score':>34}{raw_c:>12.4f}{raw_c / cal_c:>9.2f}x")
print(f"{'escalate on calibrated score':>34}{cal_c:>12.4f}{1.0:>9.2f}x")
print(f"{'escalate everything':>34}{ESCALATE_COST:>12.4f}"
      f"{ESCALATE_COST / cal_c:>9.2f}x")
print(f"{'escalate nothing':>34}{PREV * MISS_COST:>12.4f}"
      f"{PREV * MISS_COST / cal_c:>9.2f}x")

print()
print()
print("And what recalibration changes. It is a monotone map, so it changes")
print("no ranking whatsoever.")
print()
print(f"{'':>26}{'AUC':>9}{'ECE':>9}{'recall@k':>11}{'escalation cost':>18}")
print("-" * 73)
k_b = dep["B"][0]
print(f"{'before recalibration':>26}{auc(B_POS, B_NEG):>9.4f}{ece:>9.3f}"
      f"{sum(B_POS[k_b:]):>11.3f}{raw_c:>18.4f}")
print(f"{'after recalibration':>26}{auc(B_POS, B_NEG):>9.4f}{0.0:>9.3f}"
      f"{sum(B_POS[k_b:]):>11.3f}{cal_c:>18.4f}")

print(f"""
The construction is the point of the first table. Model A's errors are spread through the
middle of the score range; model B is cleanly separated except for a lump of confusion at
each extreme. Both have AUC {auc(A_POS, A_NEG):.4f}, by construction.

If AUC were a summary of deployed quality, these two would be interchangeable. The
deployment table says they are not. At the threshold reaching {0.80:.0%} recall, model A
gets precision {dep['A'][2]:.3f} and model B gets {dep['B'][2]:.3f} -- a
{dep['B'][2] / dep['A'][2]:.1f}-fold difference -- with false alarms of
{dep['A'][3]:.0f} against {dep['B'][3]:.0f} per thousand and expected cost at
{RATIO:.0f}:1 in a ratio of {dep['B'][4] / dep['A'][4]:.2f}
(eq:auc-averages-over-thresholds-you-will-not-use).

The threshold-by-threshold table shows where AUC's tie comes from. A wins at
{wins['A']} operating points and B at {wins['B']}, and the margins cancel exactly enough
to tie. **AUC is correct and
it is answering a question about the average over a range of thresholds**, while a
deployed system occupies exactly one of them, chosen for reasons -- a recall commitment, a
staffing constraint, a latency budget -- that have nothing to do with the average.

That does not make AUC useless. It makes it a *model selection* statistic and not a
deployment one, which is a distinction worth keeping because the two get reported in the
same table.

The reliability table is the second failure and it is the one that matters more as
systems get more automated. Model B's raw score in bin {8} reads {rel[8][0]:.3f} while the
empirical positive rate in that bin is {rel[8][1]:.3f} -- a gap of
{rel[8][0] - rel[8][1]:.3f}. Weighted across bins the expected calibration error is
**{ece:.3f}**.

AUC does not move by a thousandth in response to any of that, because AUC depends only on
the ordering and calibration is a property of the *values*. **A model can be perfectly
ranked and systematically wrong about how confident it is**, which is exactly
cite:hendrycks2020mmlu's finding restated: models frequently do not know when they are
wrong.

The escalation table prices it. A policy that escalates when expected miss cost exceeds
escalation cost pays {cal_c:.4f} per item on calibrated scores and {raw_c:.4f} on raw ones
-- {raw_c / cal_c:.2f} times more (eq:calibration-is-required-for-decisions) -- against
{ESCALATE_COST:.4f} for escalating everything and {PREV * MISS_COST:.4f} for escalating
nothing.

Read those last two rows carefully, because they are the useful check. The whole value of
a selective policy is the gap between it and the two trivial policies, and an uncalibrated
score can spend most of that gap without anything appearing to be wrong.

This is ch:sd-routing-caching's cascade result arriving from the metric side. That chapter
found the cascade is a bet on a verifier; this listing says what the verifier has to
produce. **A router needs a probability, not a rank**, and a score that was validated by
AUC has never been checked for the property the router depends on.

The last table is the summary and the recommendation. Recalibration is a monotone map, so
AUC is unchanged to four decimal places and recall at the operating threshold is unchanged
exactly. ECE goes to zero and escalation cost falls {raw_c / cal_c:.2f} times.

**Nothing about the model changed and every decision it feeds got better.** Which is the
argument for treating calibration as a required post-processing step rather than a research
topic: it is a one-dimensional fit on a held-out set, it cannot hurt the ranking metrics
because it cannot change the ranking, and it is the only thing standing between a score and
a decision.""")
```

```
model A AUC: 0.8166
model B AUC: 0.8166

    model   threshold    recall   precision   false alarms/1k   cost @25:1
--------------------------------------------------------------------------
        A           4     0.860       0.175             364.0       0.6790
        B           6     0.815       0.400             110.2       0.5258
```

The AUC is identical, yet there is **2.3× the precision** at the same recall target. False alarms
are 364 against 110 per thousand ({{eq:auc-averages-over-thresholds-you-will-not-use}}).

```
  threshold   A recall    A prec   B recall    B prec   better
--------------------------------------------------------------
          2      0.970     0.112      0.887     0.154        B
          4      0.860     0.175      0.879     0.320        B
          6      0.600     0.298      0.815     0.400        B
          8      0.240     0.442      0.517     0.311        A
          9      0.100     0.497      0.278     0.201        A
```

Model A wins at 3 operating points and model B at 6, and the margins cancel out to a tie. **AUC
is a model-selection statistic, not a deployment one.**

```
   bin   raw score   empirical P(pos)      gap    weight
--------------------------------------------------------
     3       0.350              0.003    0.347    0.1089
     5       0.550              0.597   -0.047    0.0090
     8       0.850              0.856   -0.006    0.0251
     9       0.950              0.201    0.749    0.1244
--------------------------------------------------------
   ECE                                   0.234
```

The top bin reads **0.95** but contains only **20%** positives. AUC does not move by a thousandth
in response. Calibration is a property of the score values, and AUC only sees their order.

```
                            policy   cost/item   vs best
--------------------------------------------------------
             escalate on raw score      0.4662     2.65x
      escalate on calibrated score      0.1757     1.00x
               escalate everything      0.5500     3.13x
                  escalate nothing      0.5580     3.18x
```

Raw scores cost **2.65×** as much as calibrated ones
({{eq:calibration-is-required-for-decisions}}). Note the trivial policies too, at 3.13× and
3.18×. **An uncalibrated score throws away most of the value of having a policy at all.**

```
                                AUC      ECE   recall@k   escalation cost
-------------------------------------------------------------------------
      before recalibration   0.8166    0.234      0.815            0.4662
       after recalibration   0.8166    0.000      0.815            0.1757
```

**Nothing about the model changed and every decision it feeds got better.**

## 10. Production Considerations

Write the cost ratio down. It already exists in someone's head. Putting it in the evaluation
config ends the whole argument about which F-score to use.

Report expected cost next to whatever metric your dashboard shows. It adds only two numbers. It
is the only column that answers the question people are really asking.

Set the threshold from the cost ratio and the prevalence, not from the metric's argmax.
Recompute it whenever either of them changes.

Treat AUC as a statistic for choosing models. Report deployed precision and recall at your chosen
operating point separately. Putting both in one table invites readers to mix them up.

Recalibrate on a held-out set before shipping, and monitor ECE afterwards. Recalibration is a
monotone map, so it cannot damage any ranking metric.

Never feed a raw score into a decision based on expected cost. Routing, abstention, escalation
and cascades all multiply the score by a cost. Multiplying only makes sense if the number really
is the probability it is called.

Watch prevalence. Every threshold in this chapter depends on it, and it drifts even when nobody
deploys anything.

## 11. Common Mistakes

**Reporting accuracy on an imbalanced problem.** It measures the prevalence. The model only adds
the rest.

**Choosing an F-score by taste.** F1, F2 and F0.5 encode 3:1, 6.4:1 and 0.3:1. Pick the ratio
first. The F-score then follows, or you no longer need it.

**Using the metric's argmax as the threshold.** The argmax is best only for the metric's hidden
ratio, which is almost certainly not yours.

**Comparing models by AUC and then deploying at a fixed recall.** Equal AUC allows a 2.3× gap at
the operating point.

**Validating a routing model with AUC.** AUC ignores exactly the property a router depends on.

**Treating calibration as an academic nicety.** It is a one-dimensional fit that changes no
ranking and halves the cost of every decision that uses the score.

## 12. Failure Modes

**Threshold frozen at a metric's argmax.** The cost ratio changed two years ago when the product
moved to richer customers. The threshold did not.

**Silent calibration drift.** The model shipped calibrated. Then the input distribution moved,
and every abstention decision has been slightly wrong since. AUC stayed the same throughout.

**A cascade tuned on an uncalibrated verifier.** The routing thresholds were fitted to raw
scores. So the savings are real, but smaller than the model predicted, and they will not carry
over to the next model version.

**Prevalence shift mistaken for the model getting worse.** Precision falls because the base rate
(how common the target is) fell. The model is retrained, and the new model shows the same fall.

**An aggregate score hiding a capability failure.** F1 improves by 2 points while one specific
kind of input fails completely. That is exactly the situation {{cite:ribeiro2020checklist}}
built behavioural testing for.

**An underpowered metric comparison.** Two models differ by 0.4 F1 on a 600-item set. The
difference is reported as an improvement. But {{cite:card2020power}}'s analysis says a set that
small could not have detected it. (*Power* is a test's ability to detect a real difference.)

## 13. Alternatives

**Expected cost with an explicit ratio.** This is the recommendation here. It needs two numbers
your organisation already argues about, and it answers the question directly.

**Precision at fixed recall (or the reverse).** This reports performance at the operating point
you actually commit to. It is simple and honest, but you must state the commitment first.

**Cost curves over a range of ratios.** Plot expected cost against $c_{\text{FN}}/c_{\text{FP}}$
instead of picking one ratio. This shows where the decision is sensitive. It is harder to
summarise.

**Proper scoring rules.** The *Brier score* or *log loss* score the probability directly, so both
calibration and ranking ability are in the number. They are excellent, but they do not break down
into the precision-and-recall language that stakeholders use.

**Behavioural test suites.** This is {{cite:ribeiro2020checklist}}'s approach: a grid of tests,
each for a specific capability, instead of one combined number. It catches what any single number
hides, at the price of many numbers instead of one.

## 14. Evaluation

Estimate your cost ratio from incident data: the real cost of a false positive and of a false
negative. Report a range rather than a single value.

Recompute your threshold from that ratio. Measure the extra cost of your current threshold. The
number is usually bigger than anyone expects.

Plot the *reliability diagram* (predicted probability against observed rate) for any score used
in a decision. Compute ECE and set an alert threshold on it.

Measure precision at your committed recall for every model you compare. Stop reporting AUC as if
it answered that question.

Run a power analysis before declaring that one metric is better than another, following
{{cite:card2020power}}. Most reported improvements on small evaluation sets could not have been
detected at the set size used.

## 15. Advanced Concepts

The cost model in {{sec:9-practical-example}} treats every false positive as equally expensive,
and every false negative too. That is the same simplification this chapter criticises, just
applied one level up. In reality, both cost distributions are *heavy-tailed*: one missed fraud
can cost more than a hundred others put together. The correct goal is expected cost under the
*joint* distribution of outcome and size, not a ratio of averages. Where the size of the loss
is linked to the score, the best threshold moves further than the ratio model suggests. That link
is common for fraud and rare for content moderation. You can work out the direction from data
most teams already have, yet the calculation is almost never done.

The calibration story also has a catch that weakens the simplest fix. Global recalibration evens
out calibration on average. But it can leave every subgroup miscalibrated in opposite directions.
Take a model that is overconfident on one segment and underconfident on another. It can
recalibrate to an ECE near zero with both errors still there. So ECE is necessary, but far from
enough. The honest version is calibration *by stratum* (separately for each group), using the
same groups you would use for a fairness analysis. This is
{{eq:biased-sampling-distorts-composition}} from {{ch:ops-observability}} appearing for the third
time: an overall number that is correct, built from errors that cancel out.

There is a link to {{ch:ev-why-hard}} worth making clear. That chapter's answer to the
reference-sampling problem was to prefer an acceptance predicate, which is a harder, more
yes-or-no judgement. This chapter finds that yes-or-no judgements carry hidden cost models. Both
are true. Together they say the escape from reference sampling is not free. You swap a level you
cannot measure for one you can, but only if you state a cost ratio you have been avoiding. **Most
evaluation problems, followed far enough, end in a decision somebody did not want to write
down.**

Finally, the AUC construction generalises in a useful way. Any two ROC curves with equal area
and a crossing point disagree about which model is better. Crossing is the *normal* case, not an
exception, because models differ in where they focus their strength. So comparing by AUC is only
safe when one curve is above the other everywhere. That is easy to check with one plot, and
almost nobody checks it.

## 16. Connection to Previous Chapters

{{eq:metric-choice-manufactures-the-finding}} from {{ch:ev-why-hard}} appears here in the form of
costs. The metric's hidden ratio decides the threshold, and the threshold decides the deployed
system.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} was the first
statement of this result in this book, for a similarity threshold. This chapter shows it holds
for every classification metric.

{{eq:cascade-is-a-verifier-bet}} from the same chapter needs what
{{eq:calibration-is-required-for-decisions}} supplies. A cascade's routing arithmetic multiplies
a score by a cost, and only a calibrated score is the quantity being multiplied.

{{eq:reference-scoring-penalises-valid-answers}} from {{ch:ev-why-hard}} explains why open-ended
tasks get reduced to yes-or-no judgements in the first place. That is how they inherit this
chapter's problems.

## 17. Exercises

1. Find the hidden cost ratio of the metric your team currently optimises. Do it by finding the
   ratio whose best threshold matches your metric's argmax.

2. Estimate your true cost ratio from incident data. Compute the extra cost of your current
   threshold.

3. Build two models with equal AUC that differ by at least 2× in precision at a fixed recall.
   What difference in their structure produces the gap?

4. Plot a reliability diagram for a score in your system and compute ECE. Then compute it for
   each segment separately and compare.

5. Model heavy-tailed costs that are linked to the score, and recompute the best threshold. How
   far does it move from the ratio-of-averages answer?

## 18. Interview Questions

1. Our classifier is 94% accurate. Is that good?

2. What cost ratio does F1 assume, and how would you find out?

3. Two models have the same AUC. Can you swap one for the other?

4. Why can AUC not detect a calibration problem?

5. We route to a bigger model when confidence is below 0.7. What do you check first?

6. When is it safe to compare two models by AUC?

## 19. Research Questions

1. How far do the best thresholds move under realistic costs that are heavy-tailed and linked to
   the score, compared with the ratio-of-averages model?

2. How fast does calibration decay under real production distribution shift? Can you predict the
   decay rate from changes in the inputs?

3. How often do ROC curves cross in practice for models compared in published benchmarks? How
   often would the ranking change at a realistic operating point?

4. Can calibration for each subgroup be kept up cheaply enough to be a default clean-up step,
   rather than a special fairness fix?

## 20. Chapter Summary

Classification metrics are decision rules dressed up as descriptions.

At 6% prevalence, accuracy reads **0.940** for a classifier that always says no, beating five of
eight thresholds. F1's argmax is cost-optimal at about **3:1**
({{eq:f1-asserts-a-cost-ratio}}). So a team at **40:1** that follows it pays **141%** more than
the best cost, and a team at **500:1** pays **1,614%** more. The model is unchanged, because
**the entire loss is in the threshold**
({{eq:threshold-is-the-decision-not-the-model}}). And the mismatch is worst on *balanced*
problems, the reverse of F1's reputation.

AUC escapes the threshold by averaging over all of them, which creates a different problem. Two
models with AUC **0.8166** differ **2.3×** in precision at the same 80% recall
({{eq:auc-averages-over-thresholds-you-will-not-use}}). That happens because their ROC curves
cross, and crossing is the normal case.

AUC also cannot see calibration, because it ignores every monotone transform. At ECE **0.234**,
an escalation policy using raw scores costs **2.65×** as much as one using calibrated scores. It
also wastes most of the gap between a selective policy and escalating everything
({{eq:calibration-is-required-for-decisions}}). Recalibration fixes this, and it changes AUC by
nothing and recall by nothing.

The thread through all four results is the same. Each metric quietly answers a question next to
the one being asked. F1 answers "what if mistakes cost 3:1?" AUC answers "what about the average
threshold?" Accuracy answers "what is the prevalence?" None of them is wrong, and none of them is
the real question. They survive because the real question needs someone to write down a cost
ratio. That is a management decision disguised as a technical one.

Carry forward two rules: **the threshold is the decision**, and **calibrate before you compute
with a score**.

## 21. Further Reading

- {{cite:hendrycks2020mmlu}}: the calibration finding that comes with the accuracy headline.
  It is the half that has lasted better.
- {{cite:ribeiro2020checklist}}: behavioural testing as the alternative to a single combined
  score, with evidence that combined scores hide bugs you could fix.
- {{cite:card2020power}}: how large a test set must be before a difference in a metric can be
  detected. Most comparisons skip this step.
- {{cite:chen2023frugalgpt}}: cascade routing, whose economics depend on exactly the calibrated
  probability this chapter argues for.
