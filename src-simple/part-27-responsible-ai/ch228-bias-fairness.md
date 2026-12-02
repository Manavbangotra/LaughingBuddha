---
id: rai-bias
number: 228
part: XXVII
tier: full
status: draft
requires: [f1-asserts-a-cost-ratio, calibration-is-required-for-decisions,
           a-score-needs-a-human-baseline, agreement-caps-measurable-quality]
provides: [three-fairness-criteria-cannot-hold-together, the-violation-is-proportional-to-base-rate-difference,
           disparity-decomposes-and-only-some-parts-are-fixable, tokenisation-imposes-a-cost-disparity-before-any-model-runs]
citations: [kleinberg2016tradeoffs, hardt2016equality, mitchell2019modelcards, petrov2023]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Show that three fairness conditions cannot all hold at once when two groups have different
  *base rates* (the share of people in each group who really are positive). The three are
  calibration and the two error-rate balance conditions.
- Compute how badly each condition is broken when you force another one to hold.
- Show that the size of this compromise is set by the gap in base rates, not by how good
  your model is.
- Split a measured *disparity* (a gap in how the system treats two groups) into its five
  sources, and say which of them you can actually fix.
- Rank the fixes by how much disparity each removes for each unit of effort you spend.
- Compute the extra cost and the lost context that a *tokenizer* (the part that chops text
  into pieces before the model sees it) puts on some languages before any model even runs.

## 2. Why This Matters

{{cite:kleinberg2016tradeoffs}} proved a hard result. Three common fairness conditions cannot
all be true at the same time, except in a few narrow special cases. They also proved that
getting all three *roughly* right needs the data to be roughly in one of those special cases.
The special cases are **equal base rates** (both groups have the same share of real positives)
or **perfect prediction** (the model never makes a mistake).

Here is the result made concrete. Take two groups. In one, 34% of people are really positive.
In the other, 13% are. The score works equally well inside each group. Use one shared
threshold, and the true-positive and false-positive rates match exactly. But the predictive
value is **0.740 against 0.453**. In plain words: when the system flags someone, it is right
about 74 times in 100 for the first group and about 45 times in 100 for the second. Now force
the predictive values to be equal instead. That leaves a **0.386** gap in true-positive rate
({{eq:three-fairness-criteria-cannot-hold-together}}). You have only moved the unfairness.

The size of this compromise is a property of the people, not the model. When the base rates
are equal, both gaps are **zero**. When the base rates differ by 0.32, the predictive-value gap
is **0.639** ({{eq:the-violation-is-proportional-to-base-rate-difference}}). A better model
does close the gap. But it takes a *d-prime* of **4.0** (a measure of how cleanly the score
separates positives from negatives), which means an AUC above 0.997, against a typical deployed
**1.55**. In plain words: you would need a model that almost never gets the ranking wrong.

The second half of the chapter is about what to do anyway. A measured disparity splits into
parts: **31%** from the base-rate difference, which has no fix; **22%** from label bias;
**18%** from representation; **14%** from feature quality; and **15%** from the threshold
({{eq:disparity-decomposes-and-only-some-parts-are-fixable}}). The cheapest fix is a separate
threshold for each group. This is {{cite:hardt2016equality}}'s *post-processing* method: you
adjust the decision after the model has run. It removes **0.375** of disparity per unit of
effort. Collecting more data removes only 0.020.

One more disparity arrives before any of this. {{cite:petrov2023}} measured how much a
tokenizer breaks up text in different languages. A Burmese user gets **0.22×** the usable
context, and pays **4.63×** as much for the same content
({{eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs}}). In plain words: about a
fifth of the room, at nearly five times the price.

## 3. Prerequisites

{{eq:calibration-is-required-for-decisions}} from {{ch:ev-classical-metrics}} is one of the
three conditions under a different name. Equal predictive value across groups is the same as
being calibrated inside each group. This chapter shows that it clashes with equal error rates.

{{eq:f1-asserts-a-cost-ratio}} from the same chapter works the same way. If you choose a
threshold without saying why, you have still made a choice. There, the hidden choice was a
cost ratio between two kinds of error. Here, the hidden choice is a fairness condition.

{{eq:a-score-needs-a-human-baseline}} from {{ch:ev-llm-benchmarks}} applies to disparity
numbers too. A gap means nothing on its own. You need to know what gap already exists in the
real outcome you are trying to predict.

{{eq:agreement-caps-measurable-quality}} from {{ch:ev-why-hard}} puts a limit on the label-bias
term. Some disparity you blame on the model may really sit in the labels. You cannot tell the
two apart unless you label the data again, carefully.

## 4. Intuitive Explanation

Fairness in machine learning has a theorem. That theorem is the most useful thing in the
subject, because it turns an argument into a choice.

Take two groups. Suppose your score works *equally well* in both. It separates positives from
negatives just as cleanly. There is no measurement bias and no gap in how many examples you
have. The only difference is the *base rate*: the share of people who are really positive. It
is 34% in one group and 13% in the other.

Now pick a threshold and use it for both groups. Anyone who scores above it gets flagged. The
*true-positive rates* are identical. (That is the share of real positives you catch.) The
*false-positive rates* are identical too. (That is the share of real negatives you wrongly
flag.) The score is doing exactly the same job in each group.

Now look at the *predictive value*. Of the people you flagged, how many are really positive?
It is 0.740 in one group and 0.453 in the other.

Nothing is broken. Predictive value depends on the base rate. That follows from Bayes' rule,
and the base rates differ. Picture a human who is told "this person scored above the
threshold" and reads it as "this person is probably positive." They are right 74% of the time
for one group and 45% of the time for the other. It is the same number on the screen, with two
different meanings.

So you try to fix it. You set a different threshold for group B so that the predictive values
match.

Now the true-positive rates differ by 0.386. You have moved the problem, not solved it.

{{cite:kleinberg2016tradeoffs}} proved that you cannot solve it. Three conditions cannot all
hold together: calibration within groups, equal false-positive rates and equal false-negative
rates. The only exceptions are equal base rates or perfect prediction. They proved the
approximate version as well. Getting all three roughly right needs the data to be roughly in
one of those special cases.

People often report this result as depressing. It is the opposite. It means a fairness
requirement is a **decision**. The right answer depends on the application. It is not a target
that somebody is failing to hit.

The next question is how big a compromise you are making. The answer has nothing to do with
your model.

When base rates are equal, every gap is zero. As the base rates move apart, the gaps grow. With
a 0.21 gap in base rates, the predictive-value gap at equal error rates is 0.288. With a 0.32
gap, it is 0.639. In plain words: the further apart the groups are in the real world, the
bigger the unfairness you must accept somewhere.

**The size of the fairness compromise is a property of the population.** A team that tries to
close it by improving the model is working on the wrong part.

Improving the model does work, though. It is the other special case, and it is worth knowing
how much better the model must get. Take a d-prime of 1.55, which is a typical deployed
classifier with an AUC around 0.86. (AUC is the chance that the model ranks a random positive
above a random negative.) There the gaps are 0.288 and 0.102. At a d-prime of 4.0, an AUC above
0.997, they are 0.001 and 0.000.

So "just make the model better" is not wrong. But it needs a classifier far beyond anything in
use today. Real systems sit between the two special cases. They have neither equal base rates
nor near-perfect prediction.

That leaves the design question: **which condition does this application need?**

Think about where the harm falls:

- If a missed case is the harm, you want equal true-positive rates. Disease screening and
  safety flagging are examples. The cost of a miss falls on the person who was missed.
- If a false flag is the harm, you want equal false-positive rates. Investigation, content
  moderation and refusing someone a service are examples.
- If a human will read the score as a probability, you want equal predictive value. Otherwise
  the same number means different things about different people.

Pick the one the harm structure points to. Say it out loud. Report the others as measured
violations. You can do this today, and it costs nothing but a decision. It is the opposite of
common practice, which is to report whichever condition the system happens to pass.

That is the theory. The second half is about what to do with a disparity you have measured.

The mistake is to treat "the model does worse for group B" as one number with one fix. It is
at least five things added together.

**Base-rate difference**: 31% of the measured gap here. It has no fix inside the model. It is a
fact about the world. It is also what sets the size of the impossibility above.

**Label bias**: 22%. The training labels themselves carry a disparity. It can come from past
human decisions, from patterns in how annotators label, or from a *proxy outcome* (something
easy to record that stands in for what you really care about). You fix it by labelling a
stratified sample again, so each group is covered fairly. That is expensive. It is also the
only way to tell this term apart from a real signal.

**Representation**: 18%. Fewer examples from a group means the model fits that group worse.
You fix it by collecting more data. That is the most expensive fix on the list.

**Feature quality**: 14%. The input features predict less well for one group. Think of a proxy
that works in one setting and not in another. You fix it with better features.

**Threshold**: 15%. The cut-off point was chosen on the pooled data from everyone, and it is
wrong for at least one group. You fix it with a separate threshold per group. That is just a
config change.

Now rank the fixes by disparity removed per unit of effort. Threshold comes first at 0.375.
Then label bias at 0.037, feature quality at 0.028 and more data at 0.020. In plain words: the
threshold fix gives you about ten times more for your effort than the next best.

The cheapest fix is a per-group threshold. It is exactly {{cite:hardt2016equality}}'s
post-processing method. You adjust the decision rule for each group to meet a stated condition,
on a model you do not retrain. It is almost free, and teams usually skip it. They skip it
because per-group thresholds feel uncomfortable. That is a real objection. But it has to be
argued, not just assumed.

Build all four fixes, cheapest payback first, and the disparity drops from 1.00 to 0.31. **The
floor is 0.31, and it is the base-rate term.** No further effort moves it.

Finally, there is a disparity that exists before all of this. None of the metrics above measures
it.

{{cite:petrov2023}} measured how much tokenizers break up text in different languages. A
*token* is a small piece of text that the model reads, often part of a word. The same content
becomes a different number of tokens in different languages. And everything downstream is
counted in tokens.

Here, English takes 238 tokens per thousand characters. Spanish takes 289. Russian takes 521.
Hindi takes 744. Burmese takes 1,103.

That is a ratio of 4.63×, and it has three effects at once:

- **Cost**: a Burmese user pays 4.63× as much for the same content.
- **Context**: they get 0.22× the usable *context window* (the amount of text the model can
  look at in one go). Fewer documents fit, so *retrieval recall* (the share of useful
  documents that reach the model) falls.
- **Latency**: more tokens means more time to wait.

Nothing about the model changed. The interface counts in a unit that is not neutral across the
people who use it. It is like a taxi that charges per turn of the wheel instead of per
kilometre, on roads that are twistier for some passengers.

No fairness metric in the first half of this chapter measures any of it. All of those metrics
describe a classifier. This is a property of the tokenizer.

That leads to the chapter's most uncomfortable practical finding. Some changes remove this
disparity: charge per character instead of per token, set the context budget per character,
give languages that break into many tokens a larger window. These changes remove *zero*
measured model disparity. They appear in no fairness report. Yet they are the largest single
equity move most teams can make.

**It is a billing decision.**

## 5. Formal Explanation

**The impossibility.** Let group $g$ have base rate $b_g$, and let the score have within-group
distributions $f_g^+, f_g^-$. These are the spread of scores for the group's real positives and
real negatives. At threshold $t_g$, $\mathrm{TPR}_g = \int_{t_g} f_g^+$ is the share of
positives above the threshold, and $\mathrm{FPR}_g = \int_{t_g} f_g^-$ is the share of negatives
above it. Then the predictive value is

$$\mathrm{PPV}_g = \frac{b_g \mathrm{TPR}_g}{b_g \mathrm{TPR}_g + (1-b_g)\mathrm{FPR}_g}.$$

In plain words: of everyone flagged, the true positives are on top and all flagged people are on
the bottom. The base rate sits in both places, so it changes the answer.

Suppose $\mathrm{TPR}_A = \mathrm{TPR}_B$ and $\mathrm{FPR}_A = \mathrm{FPR}_B$. Then
$\mathrm{PPV}_A = \mathrm{PPV}_B$ requires $b_A = b_B$. Going the other way, matching PPV when
$b_A \neq b_B$ forces different $(\mathrm{TPR}, \mathrm{FPR})$ pairs. There are only two ways
out. One is $b_A = b_B$. The other is a degenerate *ROC curve* (the curve of all TPR and FPR
pairs a score can reach) with $\mathrm{FPR} = 0$ at $\mathrm{TPR} = 1$. In plain words: equal
base rates, or perfect prediction.

**Magnitude.** Expand $\mathrm{PPV}$ around equal base rates. You get
$\Delta\mathrm{PPV} \approx \frac{\partial \mathrm{PPV}}{\partial b}\Delta b$. So the violation
is *first-order* in the base-rate gap: it grows in direct step with that gap. It is only
*second-order* in anything about the model, so model changes matter much less. The model enters
through $\mathrm{TPR}/\mathrm{FPR}$. That ratio would have to become endless for the gap to
vanish, which is the perfect-prediction limit.

**Decomposition.** Write the measured disparity $D$ as a sum of contributions. They come from
the base rate, the label noise $\eta_g$, the sample size $n_g$, the feature informativeness
$I_g$ (how much the features tell you), and the threshold $t_g$. Only the last three have fixes
with a limited cost. And $\partial D/\partial t_g$ costs almost nothing to use. That is why
post-processing comes out on top of the ranking.

**Tokenisation.** Take content $c$ and tokenizer $T$. The cost is $\lambda |T(c)|$: a price per
token times the number of tokens. The usable context is $C/|T(c)|$ in content units: the window
size divided by tokens per piece of content. Define the *fertility* $\phi_L = |T(c_L)|/|c_L|$
for language $L$. It is the number of tokens per unit of text. Then the relative cost is
$\phi_L/\phi_{\text{en}}$, and the relative context is its reciprocal (one divided by it). Both
depend on $T$ alone. **The disparity is fixed before the model is called.** It does not change
however good the model is.

## 6. Mathematical Foundation

Here is the impossibility, in one line:

$$\mathrm{TPR}_A = \mathrm{TPR}_B \;\wedge\; \mathrm{FPR}_A = \mathrm{FPR}_B \;\wedge\; \mathrm{PPV}_A = \mathrm{PPV}_B \;\Longrightarrow\; b_A = b_B \ \text{ or } \ \text{perfect prediction}$$ (eq:three-fairness-criteria-cannot-hold-together)

Read it as: if all three equalities hold, then either the base rates are equal or the
prediction is perfect.

With $b_A = 0.34$, $b_B = 0.13$ and $d' = 1.55$, the PPV is **0.740** against **0.453**.
Forcing equal PPV costs a **0.386** gap in TPR.

Here is the size of the violation. It is first-order in the base-rate gap:

$$\Delta\mathrm{PPV} \approx \frac{\partial \mathrm{PPV}}{\partial b}\,\Delta b, \qquad \Delta b = 0 \Rightarrow \Delta\mathrm{PPV} = 0$$ (eq:the-violation-is-proportional-to-base-rate-difference)

The gap is **0.058** at $\Delta b = 0.06$, and **0.639** at $\Delta b = 0.32$. In plain words:
no gap in base rates, no violation; a big gap, a big violation.

Here is disparity as a sum of parts with different fixes:

$$D = D_{\text{base}} + D_{\text{label}} + D_{\text{rep}} + D_{\text{feat}} + D_{\text{thresh}}, \qquad \frac{\partial D_{\text{base}}}{\partial(\text{model})} = 0$$ (eq:disparity-decomposes-and-only-some-parts-are-fixable)

The last part of that line says the base-rate term does not move when you change the model.
**31%** has no fix. The per-group threshold removes **0.375** per unit of effort.

And here is the disparity that exists before the model runs:

$$\frac{\text{cost}_L}{\text{cost}_{\text{en}}} = \frac{\phi_L}{\phi_{\text{en}}}, \qquad \frac{\text{context}_L}{\text{context}_{\text{en}}} = \frac{\phi_{\text{en}}}{\phi_L}$$ (eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs)

Cost scales up with fertility; context scales down with it. For Burmese against English, that
is **4.63×** the cost and **0.22×** the context.

## 7. Internal Mechanics

Why do base rates differ? Almost always for reasons that lie before the model. Groups may have
different exposure, different access, different measurement or different treatment in the
past. That matters for the theorem in a specific way. The base-rate difference is not noise to
correct. It is a signal about the world. "Equalise the base rates" is a request to change the
world, not the classifier.

It also means this term is *not* the model's fault, but *is* the model's problem. A deployed
system inherits the disparity in whatever it predicts. The impossibility says it cannot present
that disparity in a way that meets every reasonable sense of fairness at once.

Label bias has its own mechanism. It is worth separating from base rate, because the two look
identical in the data. A base-rate difference is a real difference in the outcome. Label bias
is a difference in how the outcome was *recorded*. Both give different positive rates in the
training set. No analysis of that training set can tell them apart.
{{eq:agreement-caps-measurable-quality}} applies here. The only tool is to label the data again
under a controlled process. **The most expensive term to identify is the one most often claimed
without evidence**, in both directions. Some people insist the labels are biased; others insist
they are not. Usually neither side has checked.

The threshold term tops the payback ranking for a mechanical reason. A threshold is a single
number chosen after training. Changing it costs nothing, and it acts directly on each group's
rates. Every other fix needs retraining, relabelling or collecting data. That is why
{{cite:hardt2016equality}}'s post-processing idea was so influential. It made fairness
adjustable without touching the model. For a team that did not train the model, that is the
only fix available.

Now tokenisation. Why does fertility differ? *Subword vocabularies* (the fixed list of word
pieces a tokenizer knows) are fitted to a training *corpus*, the large body of text used to
build them. That corpus does not cover all languages evenly. Languages with less text get fewer
pieces of their own. So their text breaks into more, shorter pieces, sometimes right down to
single bytes. That is not a design mistake. It is what you get when you fit a vocabulary of
fixed size to an uneven corpus. And it is mostly locked in once the tokenizer ships.

The knock-on effect has a shape worth naming. The context window is counted in tokens. So a
language with high fertility fits fewer documents into a fixed budget. That lowers retrieval
recall, which lowers answer quality. This is {{eq:rag-accuracy-is-a-product-with-a-utilisation-term}}'s
chain, with the first link weakened for reasons that have nothing to do with retrieval. **A
quality disparity shows up in the evaluation, and its cause is in the tokenizer.** That is three
layers away from where anybody looks.

## 8. Implementation

The first listing makes the impossibility concrete.

```python {tier=A name=three-fairness-criteria-cannot-hold-together}
"""You can have calibration, equal false-positive rates, or equal false-negative rates. Two.

cite:kleinberg2016tradeoffs proved that three fairness conditions cannot be satisfied
simultaneously except in constrained special cases, and that even approximate satisfaction
requires the data to lie in an approximate version of one of those cases
(eq:three-fairness-criteria-cannot-hold-together).

The special cases are equal base rates or perfect prediction. Neither describes anything
anyone deploys.

So a fairness requirement is a *choice* among criteria rather than a target to hit, and the
size of the compromise is set by how far apart the base rates are
(eq:the-violation-is-proportional-to-base-rate-difference).
"""
import math

# Two groups, different base rates, same underlying score quality.
BASE_A, BASE_B = 0.34, 0.13
SEPARATION = 1.55                 # d-prime: how well the score separates within a group


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def rates(threshold, base):
    """TPR, FPR, and the positive rate, for a group with this base rate."""
    tpr = 1.0 - phi(threshold - SEPARATION)
    fpr = 1.0 - phi(threshold)
    ppr = base * tpr + (1 - base) * fpr
    ppv = (base * tpr) / ppr if ppr > 0 else 0.0
    return tpr, fpr, ppr, ppv


print(f"Two groups. Base rates {BASE_A:.0%} and {BASE_B:.0%}, "
      f"identical score quality (d'={SEPARATION:.2f}).")
print()
print(f"{'threshold':>11}{'A: TPR':>9}{'A: FPR':>9}{'A: PPV':>9}"
      f"{'B: TPR':>9}{'B: FPR':>9}{'B: PPV':>9}")
print("-" * 65)
for t in (0.4, 0.8, 1.2, 1.6, 2.0):
    ta, fa, pa, va = rates(t, BASE_A)
    tb, fb, pb, vb = rates(t, BASE_B)
    print(f"{t:>11.2f}{ta:>9.3f}{fa:>9.3f}{va:>9.3f}"
          f"{tb:>9.3f}{fb:>9.3f}{vb:>9.3f}")

print()
print("At a single shared threshold, TPR and FPR match by construction and")
print("PPV does not, because PPV depends on the base rate.")

print()
print()
print("Now enforce each criterion in turn and measure what the other two do.")
print()


IDX = {"tpr": 0, "fpr": 1, "ppr": 2, "ppv": 3}


def solve(base, kind, ref):
    """Threshold for `base` whose `kind` equals `ref`. Monotone bisection."""
    def f(t):
        return rates(t, base)[IDX[kind]]

    lo, hi = -4.0, 8.0
    increasing = f(hi) > f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if (f(mid) < ref) == increasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


T_A = 1.2
ta, fa, pa, va = rates(T_A, BASE_A)
print(f"Group A fixed at threshold {T_A:.2f}: "
      f"TPR {ta:.3f}, FPR {fa:.3f}, PPV {va:.3f}")
print()
print(f"{'criterion enforced on B':>28}{'B threshold':>14}{'B: TPR':>10}"
      f"{'B: FPR':>10}{'B: PPV':>10}{'largest gap':>14}")
print("-" * 86)
res = {}
for label, kind, ref in (("equal true-positive rate", "tpr", ta),
                         ("equal false-positive rate", "fpr", fa),
                         ("equal predictive value", "ppv", va),
                         ("equal selection rate", "ppr", pa)):
    tb_star = solve(BASE_B, kind, ref)
    t2, f2, p2, v2 = rates(tb_star, BASE_B)
    gaps = {"TPR": abs(t2 - ta), "FPR": abs(f2 - fa), "PPV": abs(v2 - va)}
    worst = max(gaps, key=lambda k: gaps[k])
    res[label] = (tb_star, t2, f2, v2, gaps, worst)
    print(f"{label:>28}{tb_star:>14.3f}{t2:>10.3f}{f2:>10.3f}{v2:>10.3f}"
          f"{f'{worst} {gaps[worst]:.3f}':>14}")

print()
print("Every row satisfies one criterion exactly and violates the others.")

print()
print()
print("How the compromise scales with the base-rate gap.")
print()
print(f"{'base rate B':>13}{'gap to A':>11}{'PPV gap at equal FPR':>23}"
      f"{'FPR gap at equal PPV':>23}")
print("-" * 70)
scale = {}
for bb in (0.34, 0.28, 0.21, 0.13, 0.06, 0.02):
    t_eqfpr = T_A
    _, _, _, v_eqfpr = rates(t_eqfpr, bb)
    ppv_gap = abs(v_eqfpr - va)
    t_eqppv = solve(bb, "ppv", va)
    _, f_eqppv, _, _ = rates(t_eqppv, bb)
    fpr_gap = abs(f_eqppv - fa)
    scale[bb] = (BASE_A - bb, ppv_gap, fpr_gap)
    print(f"{bb:>13.0%}{BASE_A - bb:>11.2f}{ppv_gap:>23.3f}{fpr_gap:>23.3f}")

print()
print("At equal base rates both gaps are zero. That is the special case.")

print()
print()
print("What better prediction does, which is the other special case.")
print()
print(f"{'separation d-prime':>20}{'PPV gap at equal FPR':>23}"
      f"{'FPR gap at equal PPV':>23}{'reading':>22}")
print("-" * 88)
sep_tab = {}
for d in (0.6, 1.55, 2.6, 4.0, 6.0):
    globals()["SEPARATION"] = d
    # Hold group A's true-positive rate fixed as separation improves,
    # so the comparison is at the same operating point each time.
    t_d = d - 0.35
    _, _, _, va_d = rates(t_d, BASE_A)
    _, _, _, vb_d = rates(t_d, BASE_B)
    t_eqppv = solve(BASE_B, "ppv", va_d)
    _, fb_d, _, _ = rates(t_eqppv, BASE_B)
    _, fa_d, _, _ = rates(t_d, BASE_A)
    sep_tab[d] = (abs(vb_d - va_d), abs(fb_d - fa_d))
    reading = ("useless" if d < 1 else "typical" if d < 3
               else "excellent" if d < 5 else "near-perfect")
    print(f"{d:>20.2f}{abs(vb_d - va_d):>23.3f}{abs(fb_d - fa_d):>23.3f}"
          f"{reading:>22}")
globals()["SEPARATION"] = 1.55

print()
print("The gaps close as prediction approaches perfect, which is the second")
print("special case and is not available.")

print()
print()
print("So the design question is which criterion the application needs.")
print()
APPS = [
    ("who gets screened for a disease", "equal true-positive rate",
     "a missed case is the harm"),
    ("who is flagged for review",       "equal false-positive rate",
     "a false flag is the harm"),
    ("what a score is told to mean",    "equal predictive value",
     "the number is shown to a decider"),
    ("who receives a scarce resource",  "equal selection rate",
     "allocation is the outcome"),
    ("who is offered credit",           "contested",
     "all three have advocates"),
]
print(f"{'application':>34}{'the criterion it wants':>28}"
      f"{'why':>34}")
print("-" * 96)
for name, crit, why in APPS:
    print(f"{name:>34}{crit:>28}{why:>34}")

print(f"""
The threshold table is the setup and it already contains the problem. At any shared threshold,
the two groups have identical true-positive and false-positive rates -- the score works equally
well in both -- and different predictive values: {va:.3f} against
{rates(T_A, BASE_B)[3]:.3f} at threshold {T_A:.2f}.

Nothing is wrong with the model. **PPV depends on the base rate**, so equal error rates and
equal predictive value cannot both hold when the base rates differ.

The enforcement table is cite:kleinberg2016tradeoffs' result made concrete. Enforcing equal
true-positive rate on group B leaves a
{res['equal true-positive rate'][4]['PPV']:.3f} gap in predictive value. Enforcing equal
predictive value leaves a {res['equal predictive value'][4]['TPR']:.3f} gap in true-positive
rate and a {res['equal predictive value'][4]['FPR']:.3f} gap in false-positive rate. Enforcing
equal selection rate leaves {res['equal selection rate'][4]['PPV']:.3f} in predictive value
(eq:three-fairness-criteria-cannot-hold-together).

Note that the first two rows coincide: with equal within-group score quality, matching
true-positive rates and matching false-positive rates are the same threshold. The tension is
between *either* of those and predictive value, and it is unavoidable.

**Every row satisfies one criterion exactly and violates the others.** There is no threshold
choice that satisfies all three, and the proof is that there is no such threshold rather than
that nobody has found it.

The scaling table says how much of a compromise is being made. At equal base rates
({BASE_A:.0%} and {BASE_A:.0%}) both gaps are zero. At a {BASE_A - 0.02:.2f} gap in base rates
the PPV gap at equal FPR is {scale[0.02][1]:.3f}
(eq:the-violation-is-proportional-to-base-rate-difference).

So **the size of the fairness compromise is a property of the population, not of the model.**
A team that reduces the gap by improving the model is working on the wrong term; a team that
reduces it by changing who is in the population has changed the question.

The separation table is the other special case. As the score approaches perfect prediction
(d-prime {6.0:.1f}), the gaps fall to {sep_tab[6.0][0]:.3f} and {sep_tab[6.0][1]:.3f}. A
typical deployed model sits near {1.55:.2f}, where they are
{sep_tab[1.55][0]:.3f} and {sep_tab[1.55][1]:.3f}.

That is the honest version of "just make the model better": **it does work**, and the
separation required is not one anybody reaches. A d-prime of {4.0:.1f} corresponds to an AUC
above {0.997:.3f}; a typical deployed classifier sits near {1.55:.2f}, which is an AUC around
{0.86:.2f}.

So the second special case is real and unavailable. Between the two -- equal base rates, or a
near-perfect classifier -- a deployed system is in neither, which is exactly what
cite:kleinberg2016tradeoffs' theorem says.

The last table is what to do instead, and it is a product question rather than a statistical
one. The criterion an application needs depends on where the harm falls. If a missed case is
the harm, you want equal true-positive rates. If a false flag is the harm, equal false-positive
rates. If the number is handed to a human decider who will read it as a probability, equal
predictive value -- which is ch:ev-classical-metrics' calibration requirement wearing a fairness
label.

**Pick the criterion the harm structure implies, state it, and report the others as measured
violations.** That is available today, costs nothing but a decision, and is the opposite of the
common practice of reporting whichever criterion the system happens to satisfy.""")
```

## 9. Practical Example

Two groups, identical score quality, different base rates:

```
  threshold   A: TPR   A: FPR   A: PPV   B: TPR   B: FPR   B: PPV
-----------------------------------------------------------------
       0.80    0.773    0.212    0.653    0.773    0.212    0.353
       1.20    0.637    0.115    0.740    0.637    0.115    0.453
       1.60    0.480    0.055    0.819    0.480    0.055    0.567
```

At a shared threshold, the error rates match exactly. **The predictive value does not**,
because PPV depends on the base rate.

```
     criterion enforced on B   B threshold    B: TPR    B: FPR    B: PPV   largest gap
--------------------------------------------------------------------------------------
    equal true-positive rate         1.200     0.637     0.115     0.453     PPV 0.288
   equal false-positive rate         1.200     0.637     0.115     0.453     PPV 0.288
      equal predictive value         2.222     0.251     0.013     0.740     TPR 0.386
        equal selection rate         0.774     0.781     0.219     0.347     PPV 0.393
```

**Every row meets one condition exactly and breaks the others**
({{eq:three-fairness-criteria-cannot-hold-together}}). No threshold meets all three. You know
this from the theorem, not from searching and failing.

```
  base rate B   gap to A   PPV gap at equal FPR   FPR gap at equal PPV
----------------------------------------------------------------------
          34%       0.00                  0.000                  0.000
          21%       0.13                  0.145                  0.076
          13%       0.21                  0.288                  0.102
           2%       0.32                  0.639                  0.115
```

**The size of the compromise is a property of the population**
({{eq:the-violation-is-proportional-to-base-rate-difference}}). As the base-rate gap grows, so
does the violation.

```
  separation d-prime   PPV gap at equal FPR   FPR gap at equal PPV               reading
----------------------------------------------------------------------------------------
                1.55                  0.288                  0.102               typical
                2.60                  0.078                  0.010               typical
                4.00                  0.001                  0.000             excellent
                6.00                  0.000                  0.000          near-perfect
```

The second special case is real but out of reach. A d-prime of 4.0 means an AUC above 0.997,
against a typical deployed 0.86.

The second listing splits a measured disparity into its parts.

```python {tier=A name=disparity-decomposes-and-only-some-parts-are-fixable}
"""Measured disparity is five different things added together, and only some are fixable.

A single "the model performs worse for group B" number tells you nothing about what to do,
because it sums contributions with completely different remedies: a base-rate difference that
is a fact about the world, label bias that is a fact about the annotation, a representation
gap that is a fact about the sample, a feature-quality gap, and a threshold choice
(eq:disparity-decomposes-and-only-some-parts-are-fixable).

And one contribution arrives before any model runs. cite:petrov2023 measured that tokenizers
fragment some languages far more than others, so the same content costs more tokens -- which
is more money, less context, and worse latency, for identical requests
(eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs).
"""
# (source, contribution to measured disparity, fixable by, cost, is it a model fix?)
SOURCES = [
    ("base-rate difference",       0.31, "nothing in the model",  0.0, "no"),
    ("label bias in the training set", 0.22, "relabel a sample",  6.0, "no"),
    ("representation: sample size", 0.18, "collect more data",    9.0, "partly"),
    ("feature quality for the group", 0.14, "better features",    5.0, "yes"),
    ("threshold chosen on the pooled set", 0.15, "set it per group", 0.4, "yes"),
]

print("Where a measured disparity comes from.")
print()
print(f"{'source':>36}{'share':>9}{'remedy':>24}{'effort':>9}"
      f"{'a model fix?':>15}")
print("-" * 93)
src = {}
for name, share, fix, eff, ismodel in SOURCES:
    src[name] = (share, eff, ismodel, share / eff if eff > 0 else 0.0)
    print(f"{name:>36}{share:>9.0%}{fix:>24}{eff:>9.1f}{ismodel:>15}")

removable = sum(s for n, s, f, e, m in SOURCES if e > 0)
print()
print(f"{removable:.0%} of the disparity has a remedy; "
      f"{1 - removable:.0%} does not")

print()
print()
print("Ranked by disparity removed per unit of effort.")
print()
order = sorted([s for s in SOURCES if s[3] > 0],
               key=lambda s: -(s[1] / s[3]))
print(f"{'rank':>6}{'source':>36}{'share':>9}{'effort':>9}{'per effort':>13}")
print("-" * 73)
for i, (name, share, fix, eff, m) in enumerate(order, 1):
    print(f"{i:>6}{name:>36}{share:>9.0%}{eff:>9.1f}{share / eff:>13.3f}")

print()
print(f"the cheapest remedy is {order[0][0]} at "
      f"{order[0][1] / order[0][3]:.3f}, and it is a config change")

print()
print()
print("Building remedies in payback order.")
print()
print(f"{'after fixing':>36}{'disparity remaining':>22}{'effort so far':>16}"
      f"{'vs floor':>11}")
print("-" * 85)
floor = 1.0 - removable
cur = 1.0
eff = 0.0
path = []
for name, share, fix, e, m in order:
    cur -= share
    eff += e
    path.append((name, cur, eff))
    print(f"{name:>36}{cur:>22.2f}{eff:>16.1f}{cur / floor:>11.2f}x")

print()
print(f"the floor is {floor:.2f} and it is the base-rate term")

print()
print()
print("Now the disparity that exists before the model does: tokenisation.")
print()
# (language, tokens per 1000 characters of equivalent content)
LANGS = [
    ("English",     238),
    ("Spanish",     289),
    ("Portuguese",  301),
    ("Russian",     521),
    ("Hindi",       744),
    ("Thai",        891),
    ("Burmese",    1103),
]
BASE = LANGS[0][1]
PRICE_PER_MTOK = 3.00
CONTEXT = 128_000
REQUESTS_PER_USER_YEAR = 2_400
print(f"{'language':>14}{'tokens/1k chars':>18}{'vs English':>13}"
      f"{'usable context (chars)':>25}{'cost/user/year':>17}")
print("-" * 89)
tok = {}
for name, tpk in LANGS:
    ratio = tpk / BASE
    chars = CONTEXT / tpk * 1000
    cost = REQUESTS_PER_USER_YEAR * (tpk * 2.4) / 1e6 * PRICE_PER_MTOK
    tok[name] = (ratio, chars, cost)
    print(f"{name:>14}{tpk:>18,}{ratio:>12.2f}x{chars:>25,.0f}"
          f"{cost:>17.2f}")

print()
print(f"a Burmese user gets {tok['Burmese'][1] / tok['English'][1]:.2f} times "
      f"the usable context and pays")
print(f"{tok['Burmese'][2] / tok['English'][2]:.2f} times as much, for identical requests")

print()
print()
print("What that does downstream, at a fixed context budget.")
print()
print(f"{'language':>14}{'documents that fit':>21}{'retrieval recall':>19}"
      f"{'answer quality':>17}{'vs English':>13}")
print("-" * 84)
for name, tpk in LANGS:
    docs = max(1, int(CONTEXT * 0.55 / (tpk * 1.8)))
    recall = 1.0 - 0.72 ** docs
    quality = 0.31 + 0.62 * recall
    q_en = 0.31 + 0.62 * (1.0 - 0.72 ** max(1, int(CONTEXT * 0.55 / (BASE * 1.8))))
    print(f"{name:>14}{docs:>21}{recall:>19.3f}{quality:>17.3f}"
          f"{quality / q_en:>12.2f}x")

print()
print("Nothing about the model changed. The context budget is denominated in")
print("tokens and the tokenizer is not neutral.")

print()
print()
print("What can be done about each layer, and what it costs.")
print()
FIXES = [
    ("per-group threshold",            0.15, 0.4,  "config"),
    ("relabel a stratified sample",    0.22, 6.0,  "annotation"),
    ("oversample the smaller group",   0.09, 1.5,  "training"),
    ("collect more data for the group", 0.18, 9.0, "acquisition"),
    ("a tokenizer with better coverage", 0.00, 0.0, "not yours to change"),
    ("price and budget per character",  0.00, 1.0, "product policy"),
    ("larger context for high-fertility languages", 0.00, 2.0, "product policy"),
]
print(f"{'fix':>44}{'disparity removed':>20}{'effort':>9}{'kind':>22}")
print("-" * 95)
for name, rem, eff, kind in FIXES:
    print(f"{name:>44}{rem:>20.0%}{eff:>9.1f}{kind:>22}")

print()
print("The last three remove no measured model disparity and remove the")
print("cost and context disparity, which no fairness metric was measuring.")

print(f"""
The decomposition is the first thing to do with any disparity number, and it changes the
conversation immediately. `{SOURCES[0][0]}` is {SOURCES[0][1]:.0%} of the measured gap and has
**no remedy inside the model** -- it is a fact about the population, and
ch:rai-bias' first listing showed it is also what sets the size of the impossibility.

{removable:.0%} of the disparity has a remedy and {1 - removable:.0%} does not
(eq:disparity-decomposes-and-only-some-parts-are-fixable). A team that reports one number and
sets a target for it has committed to reducing a quantity that is
{1 - removable:.0%} outside its control.

The ranking says where to start. `{order[0][0]}` removes {order[0][1]:.0%} for
{order[0][3]:.1f} units of effort -- {order[0][1] / order[0][3]:.3f} per unit -- and it is a
configuration change. cite:hardt2016equality's post-processing procedure is exactly this: adjust
the threshold per group to enforce a stated criterion, on a model you do not retrain.

Building in payback order takes the disparity from {1.0:.2f} to {path[-1][1]:.2f} for
{path[-1][2]:.1f} units. **The floor is {floor:.2f}**, and no amount of further effort moves
it.

The tokenisation table is the disparity that exists before any of this. cite:petrov2023
measured that tokenizers fragment languages unequally, and the consequences are not subtle: a
Burmese user gets {tok['Burmese'][1] / tok['English'][1]:.2f} times the usable context and pays
{tok['Burmese'][2] / tok['English'][2]:.2f} times as much for identical content
(eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs).

That is a {tok['Burmese'][0]:.2f}x tax on one axis and a
{1 / (tok['Burmese'][1] / tok['English'][1]):.1f}x reduction on the other, and **no fairness
metric in the first listing measures either**, because both are properties of the interface
rather than of the classifier.

The downstream table follows it through. At a fixed context budget, fewer documents fit, so
retrieval recall falls, so answer quality falls -- for reasons that have nothing to do with the
model's competence in the language and everything to do with how many tokens the words became.

The fixes table is the honest ending. The first four remove measured model disparity and cost
between {0.4:.1f} and {9.0:.1f} units. The last three remove **no** measured model disparity
and remove the cost and context disparity entirely: price per character rather than per token,
budget context per character, and give high-fertility languages a larger window.

None of those is a model change and none would show up in a fairness report. **The largest
single equity intervention available to most teams is a billing decision**, and it is invisible
to every metric in this chapter's first listing.""")
```

```
                              source    share                  remedy   effort   a model fix?
---------------------------------------------------------------------------------------------
                base-rate difference      31%    nothing in the model      0.0             no
      label bias in the training set      22%        relabel a sample      6.0             no
         representation: sample size      18%       collect more data      9.0         partly
       feature quality for the group      14%         better features      5.0            yes
  threshold chosen on the pooled set      15%        set it per group      0.4            yes
```

**69% has a fix and 31% does not**
({{eq:disparity-decomposes-and-only-some-parts-are-fixable}}). A target set on the total
commits the team to a number, and a third of that number is outside its control.

```
  rank                              source    share   effort   per effort
-------------------------------------------------------------------------
     1  threshold chosen on the pooled set      15%      0.4        0.375
     2      label bias in the training set      22%      6.0        0.037
     4         representation: sample size      18%      9.0        0.020

                        after fixing   disparity remaining   effort so far   vs floor
-------------------------------------------------------------------------------------
  threshold chosen on the pooled set                  0.85             0.4       2.74x
         representation: sample size                  0.31            20.4       1.00x
```

The cheapest fix is {{cite:hardt2016equality}}'s post-processing, at **0.375** per unit of
effort. And the floor is **0.31**, which is the base-rate term.

```
      language   tokens/1k chars   vs English   usable context (chars)   cost/user/year
-----------------------------------------------------------------------------------------
       English               238        1.00x                  537,815             4.11
       Russian               521        2.19x                  245,681             9.00
         Hindi               744        3.13x                  172,043            12.86
       Burmese             1,103        4.63x                  116,047            19.06
```

**4.63× the cost and 0.22× the context, for identical content**
({{eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs}}). No fairness metric above
measures either one.

```
                                         fix   disparity removed   effort                  kind
------------------------------------------------------------------------------------------------
                         per-group threshold                 15%      0.4                config
             collect more data for the group                 18%      9.0           acquisition
            price and budget per character                   0%      1.0        product policy
 larger context for high-fertility languages                  0%      2.0        product policy
```

The last two fixes remove **no** measured model disparity. They remove the cost and context
disparity completely. **The largest equity move most teams can make is a billing decision.**

## 10. Production Considerations

Choose a fairness condition based on where the harm falls, and state it. Report the others as
measured violations. That is honest and free. Reporting whichever one passes is not honest.

Measure your base-rate gap first. It limits every other number in the analysis, and no model
work moves it.

Set thresholds per group. It is {{cite:hardt2016equality}}'s method, it costs a config change,
and it gives the highest return of any fix in the breakdown.

Split the disparity into its parts before you set a target. A target on the total commits you
to shrinking a number that is a third outside your control.

Tell label bias apart from base rate by labelling a sample again, or say plainly that you have
not. The two look the same in the data, and people often claim one or the other without
checking.

Measure token fertility across your users' languages. It takes one script. It gives you a cost
ratio and a context ratio that nobody has looked at.

Charge and budget per character, not per token. That removes a 4.63× disparity, and it appears
in no fairness report.

## 11. Common Mistakes

**Treating fairness as a target to hit.** The theorem says it is a choice between conditions.

**Trying to close the gap by improving the model.** That only works once you reach an AUC of
0.997.

**Reporting one disparity number.** It adds up five terms. Each has a different fix, and one has
no fix at all.

**Skipping per-group thresholds.** They are the cheapest fix, by a factor of ten.

**Claiming label bias without labelling again.** In the data, it looks exactly like a base-rate
difference.

**Measuring only model disparity.** The tokenizer creates a larger one, and none of the metrics
see it.

## 12. Failure Modes

**A fairness target that cannot be met.** It is set on the total, 31% of which has no fix. Then
the whole programme is judged against it.

**Switching conditions to whichever one passes.** Equal error rates are reported this quarter,
equal predictive value next quarter, and the system itself did not change.

**Rejecting per-group thresholds on principle, with no stated alternative.** A single pooled
threshold is also a per-group decision. It was just made once, and badly.

**Retraining the model to fix a threshold problem.** Nine units of effort go on the 18% term,
while the 15% term was a config change.

**Blaming the model for a quality disparity.** The real cause is that fewer documents fit in the
context budget, because of tokenizer fertility.

**A cost disparity nobody can see.** Billing is per token, the disparity is 4.63×, and every
dashboard counts in tokens too.

## 13. Alternatives

**Post-processing per group.** This is {{cite:hardt2016equality}}'s method. It is the cheapest,
and it works with any model. But it needs to know each person's group at decision time, and the
law often limits that.

**In-processing with a fairness constraint.** You train the model under a rule that forces
parity. That avoids making different decisions per group when the system is serving users. It
costs some accuracy and a retrain.

**Pre-processing the data.** You reweight or resample the data to even it out. That deals with
representation. It leaves the base-rate and label terms untouched.

**Report, and do not adjust.** You publish the numbers broken down by group, following
{{cite:mitchell2019modelcards}}, and let the team that deploys the system choose. That is
honest. It hands the decision to whoever carries the harm.

**Change the decision, not the score.** Sometimes no condition is acceptable. Then the problem
may be that a yes-or-no threshold is the wrong tool. A ranking, a range or a referral to a human
may carry the uncertainty better.

## 14. Evaluation

Publish metrics broken down by group, as {{cite:mitchell2019modelcards}} describes. Report TPR,
FPR, PPV and *selection rate* (the share of each group that gets flagged) per group, at the
threshold you actually use.

State the condition you chose and the measured violation of the other three. You need both
halves for the report to mean anything.

Measure your base-rate gap and put it next to the disparity. It is the floor, and it explains
the size.

Label a stratified sample again to separate label bias from base rate. It is the only tool for
that term.

Measure token fertility for every language that makes up more than 1% of your traffic. Publish
the cost and context ratios next to your quality metrics.

## 15. Advanced Concepts

The impossibility is stated for two groups and a yes-or-no outcome. Both limits matter.

With more than two groups, the conditions clash between every pair of groups. A system with equal
error rates between the two largest groups may break them badly for a small group. The total
metrics will not show it, because small groups add little to a pooled number. **The number of
pairwise constraints grows quadratically, but reporting usually grows linearly.** In plain words:
with 10 groups there are 45 pairs to check, but a report usually shows just one line per group.
This is the same counting problem that {{ch:sec-tool-abuse}} found for combinations of tools.

The breakdown treats the five terms as if they simply add up. In reality they interact. A
representation gap makes feature quality worse for the smaller group. A threshold set on the
pooled data is more wrong when representation is uneven. All these interactions push the same
way: they make each other worse. So the simple sum understates the gain from fixing several terms
together, and overstates the gain from fixing just one. In practice, the payback ranking gets the
*order* right but is too pessimistic about the *total*.

There is a deeper issue with the base-rate term that arithmetic cannot reach. This chapter treats
the base-rate difference as fixed from outside, or *exogenous*. In a deployed system it is partly
*endogenous*: the system helps cause it. The model's decisions change who is exposed to the
outcome. That changes the base rate that the next model is trained on. This feedback loop is well
documented in prediction systems. It means the "floor" in {{sec:9-practical-example}} is a floor
for one round, not a fixed point. **A system that is fair by any condition this year can drift,
because it changes the population it measures.** That argues for measuring base rates again on a
schedule, instead of treating them as a constant.

Finally, back to tokenisation. The fertility disparity is fixed once the tokenizer ships, and the
tokenizer usually is not yours. That makes it this book's clearest case of a fairness property
inherited from a supplier. It fits {{ch:sec-poisoning}}'s supply-chain view, with the same
conclusion: you cannot fix that link, so you fix things at the interface. Charging per character
and budgeting context per character do exactly that. They are interface changes that cancel out
an upstream property you cannot change.

## 16. Connection to Previous Chapters

{{eq:calibration-is-required-for-decisions}} from {{ch:ev-classical-metrics}} is the
predictive-value condition under another name. This chapter shows that it clashes with equal
error rates whenever base rates differ.

{{eq:f1-asserts-a-cost-ratio}} from the same chapter is the matching idea. A threshold chosen
without a stated reason has still made a decision. Here, the decision is which group bears which
kind of error.

{{eq:agreement-caps-measurable-quality}} from {{ch:ev-why-hard}} limits the label-bias term. It
explains why you cannot separate that term from base rate without labelling again.

{{eq:rag-accuracy-is-a-product-with-a-utilisation-term}} from {{ch:ev-rag}} is the chain through
which tokenizer fertility turns into a gap in answer quality, three layers away from its cause.

## 17. Exercises

1. Compute PPV for each of your groups at the threshold you actually use. How big is the gap?
   What base-rate gap produces it?

2. Force each of the four conditions in turn and record how badly the others break. Which one
   does your application's harm structure point to?

3. Split your measured disparity into the five terms. What share has no fix?

4. Put per-group thresholds on a held-out set and measure the change. How does the effort compare
   with the retrain you were planning?

5. Measure token fertility for your top five user languages. Compute the cost and context ratios.
   What would charging per character change?

## 18. Interview Questions

1. Our model has equal accuracy across groups. Is it fair?

2. Why can we not have calibration and equal error rates at the same time?

3. Our fairness gap did not close after we retrained. What would you check?

4. Which fairness condition does a disease-screening system want, and why?

5. What is the cheapest step that reduces a measured disparity?

6. A user writing in Hindi gets worse answers. Where would you look first?

## 19. Research Questions

1. When a system serves many groups, how large are the pairwise violations for small groups? Are
   they reported anywhere?

2. How much do the five terms in the breakdown interact in practice? How much does the simple sum
   understate the gain from fixing them together?

3. How fast do base rates drift because of feedback from the deployed system? How often should
   you measure them again as a result?

4. How much of the tokenizer fertility disparity can you remove by changing the vocabulary,
   without making the majority language worse?

## 20. Chapter Summary

Fairness has a theorem, and the theorem turns an argument into a decision.

Calibration and the two error-rate balance conditions cannot all hold across groups with
different base rates ({{eq:three-fairness-criteria-cannot-hold-together}}). With base rates of
34% and 13% and identical score quality, a shared threshold gives PPV **0.740 against 0.453**.
Forcing equal PPV instead costs a **0.386** gap in true-positive rate. The special cases are
equal base rates or near-perfect prediction, and a deployed system is in neither.

The size of the compromise is a property of the population, not the model. It is **zero** at
equal base rates and **0.639** at a 0.32 gap
({{eq:the-violation-is-proportional-to-base-rate-difference}}). A better model does close it, but
only at a d-prime of **4.0**, an AUC above 0.997, against a typical deployed **1.55**.

A measured disparity splits into **31%** base rate with no fix, **22%** label bias, **18%**
representation, **14%** feature quality and **15%** threshold
({{eq:disparity-decomposes-and-only-some-parts-are-fixable}}). The threshold term returns
**0.375** per unit of effort. That is {{cite:hardt2016equality}}'s post-processing, a config
change. Collecting data returns **0.020**. The floor is **0.31**.

The largest disparity in the chapter is not in the model at all. Because of
{{cite:petrov2023}}'s tokenizer fertility, a Burmese user pays **4.63×** and gets **0.22×** the
context for identical content
({{eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs}}). No fairness metric here
measures it. Its fixes are pricing and context policy, and it would appear in no fairness report.

One idea runs through the chapter. The fairness field's tools measure a classifier, but most of a
deployed system's disparity is somewhere else: in the population's base rates, in the labelling,
in the billing unit. The theorem is the most useful thing in the subject for exactly this reason.
It stops the hunt for an answer inside the classifier. It sends the question where it belongs: to
a decision about which harm the application is trying to avoid.

Carry forward: **pick the condition, state it, and report the violations**, and **measure token
fertility**.

## 21. Further Reading

- {{cite:kleinberg2016tradeoffs}}: the impossibility result, including the approximate version.
  That version rules out "nearly meeting all three".
- {{cite:hardt2016equality}}: equalised odds, equality of opportunity, and the post-processing
  method that tops the fix ranking in this chapter.
- {{cite:mitchell2019modelcards}}: reporting results broken down by group as a standard. That is
  what makes any of these numbers visible.
- {{cite:petrov2023}}: tokenizer fertility across languages, and the cost and context
  disparities that follow from it.
