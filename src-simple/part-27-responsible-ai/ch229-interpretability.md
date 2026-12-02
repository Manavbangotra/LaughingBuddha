---
id: rai-interpretability
number: 229
part: XXVII
tier: full
status: draft
requires: [semantic-failure-has-no-instrument, calibration-is-required-for-decisions,
           cause-distance-drives-triage-cost, three-fairness-criteria-cannot-hold-together]
provides: [attribution-is-not-an-intervention-effect, local-fidelity-does-not-extend,
           stated-reasons-need-not-be-actual-reasons, an-explanation-serves-one-audience]
citations: [ribeiro2016lime, lundberg2017shap, turpin2023faithfulness, mitchell2019modelcards]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Tell an *attribution* (how much credit a feature gets for a prediction) apart from an
  *intervention effect* (what happens if you actually change that feature), and compute the gap
  between them from how strongly the features are correlated.
- Explain what {{cite:lundberg2017shap}}'s uniqueness theorem proves, and what it does not.
- Measure how far from the explained point a *local surrogate* (a simple model fitted to mimic
  the real one near one input) stays accurate, and spot the uses that fall outside that range.
- Rank explanation methods by what they are based on.
- Measure what share of a decision an explanation actually accounts for.
- Design a cheap test that catches explanations which do not match what really happened.
- Show that one explanation cannot serve four different audiences.

## 2. Why This Matters

Interpretability is the study of why a model gives the answers it gives. It is where
responsible AI meets engineering. And it is full of tools whose guarantees are narrower than
the way people use them.

{{cite:lundberg2017shap}} proved that one family of additive attributions has exactly one member
that meets a stated set of rules, called *axioms*. That is a real theorem. But it is about
**axioms**, not about how the model works inside. Take a pair of almost identical features with
a correlation of 0.97. The attribution for one of them is **0.211**. But if you actually change
that feature, the score moves only **0.012**. That is a factor of **17.2**
({{eq:attribution-is-not-an-intervention-effect}}). Both numbers are correct. They answer
different questions.

{{cite:ribeiro2016lime}} is careful about a similar limit, but the people using it are not. A
local surrogate explains **99%** of the variance right at the point. At distance 0.5 it explains
only **24%**, and names the same top feature just **71%** of the time
({{eq:local-fidelity-does-not-extend}}). Yet when people write a policy from a batch of
explanations, they are working at distance 0.90, where $R^2$ is **0.010**. In plain words: the
simple model fits almost nothing there.

Explanations that a model writes about itself have a worse problem.
{{cite:turpin2023faithfulness}} found that models do not always say what they think. In this
chapter's example, an explanation accounts for **36%** of what moved the decision, and leaves
**64%** unmentioned ({{eq:stated-reasons-need-not-be-actual-reasons}}). That includes a
demographic cue with 0.09 influence that is mentioned 1% of the time. Reading the explanation
catches **4%** of these hidden gaps. Swapping the order of the answer options catches **62%**,
for the price of one extra run.

Finally, four audiences want explanations that cannot be combined. Every design that uses a
single explanation scores **0.24 or below** for at least one other audience
({{eq:an-explanation-serves-one-audience}}).

## 3. Prerequisites

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} is the general problem
that this chapter's methods try to solve. An explanation is a tool for spotting a failure that
throws no error.

{{eq:calibration-is-required-for-decisions}} from {{ch:ev-classical-metrics}} names what an
explanation shown to a reviewer needs and rarely has: a confidence that means what it says.

{{eq:cause-distance-drives-triage-cost}} from {{ch:ops-agent-tracing}} explains why a debugger's
explanation must be *faithful* (true to what happened), not just *plausible* (believable). The
cause sits several steps back. A believable story about the last step is worse than no story.

{{eq:three-fairness-criteria-cannot-hold-together}} from {{ch:rai-bias}} has the same shape. It
was a set of good properties that cannot all hold at once. The useful move there was to say
which one you chose. The same move works here.

## 4. Intuitive Explanation

Two different questions both get called "explanation".

The first is: *how much of this prediction is due to this feature?* The second is: *what would
happen if this feature changed?*

Attribution methods answer the first question. People making decisions ask the second. The two
answers match only when the features are *independent*, meaning one tells you nothing about
the other.

Take a model with two near-duplicate features: `tenure_months` and `tenure_years`. Both carry
real signal, and they have a correlation of 0.97. They are almost the same number in different
units. An attribution method splits the credit between them, because both really do help
explain the prediction. So `tenure_months` gets 0.211.

Now *intervene*. Change `tenure_months` and leave everything else alone. The score moves only
0.012. Why? Because `tenure_years` still carries the same information.

That is a factor of seventeen. Neither number is wrong. The attribution correctly reports the
contribution under a rule for sharing out credit. The intervention correctly reports what
happens if you change the thing.

Think of two friends who split a restaurant bill fifty-fifty. Each one "paid half". But if one
friend had stayed home, the other would simply have paid the whole bill. The meal would still
have happened. Credit share and real effect are different things.

The gap depends on correlation alone. It is 1.0× when the features are independent, 1.7× at a
correlation of 0.60, and 17.2× at 0.97. It has no limit as the correlation gets close to one.
**Nothing in a deployed feature set is independent.** Feature engineering creates correlated
features on purpose, because having backups makes the model sturdier.

That has a specific meaning for {{cite:lundberg2017shap}}'s theorem. It is worth stating
carefully, because the paper is precise and the way people quote it is not. The theorem says
this: if you require *local accuracy*, *missingness* and *consistency*, there is exactly one
additive attribution. (Roughly: the credits must add up to the prediction, a missing feature
gets no credit, and a feature that matters more must never get less credit.) That is a strong
result, and it is a result about *axioms*. It does not say the attribution matches how the
model really works. The paper does not claim that it does.

The methods table makes the basis of each method clear:

- SHAP is based on axioms.
- LIME is based on *local fidelity*: matching the model closely near one point.
- *Permutation importance* is based on a measured change in loss when you shuffle a column.
- *Ablation*, where you remove a feature, is based on a different measured change in loss.
- *Attention weights* are based on nothing at all. They tell you where the model looked. That is
  not the same as what decided the answer.

Only a *randomised intervention* is based on cause and effect. It needs you to set the feature
yourself and watch the outcome, and most deployments cannot do that.

The second limit is about *range*. {{cite:ribeiro2016lime}} says it openly: the surrogate is
faithful locally. But how local is local?

At the point itself, the local linear model explains 99% of the variance. It names the same top
feature 100% of the time. At distance 0.25, those numbers are 70% and 86%. At distance 0.5, they
are 24% and 71%. At distance 1.0, it explains almost nothing.

Now look at how explanations get used:

- Explaining one prediction happens at distance 0.05. That is the case the method was built for,
  and it is 99% faithful there.
- Telling a user what to change happens at distance 0.60. "What to change" is a question about a
  *different* point.
- Writing a policy from a batch of explanations happens at 0.90.
- Debugging the whole model happens at 1.50.

**The method is used at distances where it does not hold.** And the failure is silent, because a
surrogate always returns coefficients.

That silence is the important part. A model asked to guess far outside its data still returns a
number, with no warning. A surrogate asked to explain a region it was not fitted on does the
same. There is no error and no warning. No field in the output records the range where the fit
was valid. So, on paper, an explanation used at distance 0.9 looks exactly like one used at
0.05. The only difference is what it describes. One describes the model. The other describes a
straight line somebody drew near it. It is like a road map of your street used to plan a drive
across the country.

There is a third problem that neither method has. It matters most for explanations shown to
people: **attributions rank features by contribution, but users need to know what to do.**

In this chapter's model, the *actionable* features carry 55% of the weight. Those are the ones a
user can change: the number of support calls and the plan tier. The top-attributed feature is
tenure, and a user can only change that by waiting.

So an explanation can faithfully report the biggest contributor and still offer no action to
take. It has answered the analyst's question inside the user's screen. Ranking by attribution
and ranking by actionability give different orders. An explanation shown to a person should use
the second.

That covers attribution. *Generated explanations*, where a model explains its own reasoning in
words, have a harder problem.

{{cite:turpin2023faithfulness}} measured it. *Chain-of-thought* explanations (the step-by-step
reasoning a model writes out) can be swayed by features the explanation never mentions. What the
model says drove the answer need not be what really did.

Count it up. Seven things influence a decision here:

- the stated evidence (0.34)
- the model's prior, meaning what it leaned towards before seeing the evidence (0.21)
- the phrasing of the question (0.14)
- the position of the answer in the list of options (0.11)
- a demographic cue (0.09)
- the length of the input (0.06)
- a formatting artefact (0.05)

The explanation mentions the stated evidence 96% of the time and the model's prior 11% of the
time. Weight each influence by how often it is mentioned. The explanation accounts for 36% of
what really moved the decision.

Sixty-four percent goes unmentioned. That includes a demographic cue that carries 0.09 of the
influence and is named 1% of the time.

**The explanation is not lying.** It reports the evidence it was asked to reason about. That
evidence really is part of the decision, and the explanation reports it accurately. The failure
is about completeness, not honesty. The difference matters because the fixes differ: you cannot
make an account more complete by asking it to be more careful. It leaves out the influences that
are not in the model's account of itself. And there is no reason to expect a generated account
to list them, because the account comes from the same process.

Would a reader notice? Almost never. An explanation swayed by a demographic cue reads exactly like
one that was not. The cue was never in the explanation's words in the first place.

So how do you test for it? Reading the explanation carefully catches 4%. Smooth, fluent writing
tells you nothing. Checking it against the evidence catches 19%.

Swapping the order of the answer options, and seeing whether the answer changes, catches 62%. It
costs one extra *inference run* (one more call to the model). That is the best value on the list
by a factor of three. It is {{ch:ev-llm-judge}}'s both-orders protocol turning up again as an
interpretability test, for the same reason. The model should not care about the order. So if a
change it should not care about changes the answer, you have found a hidden influence. You can
check this without knowing anything about how the model works inside.

Finally: who is the explanation for?

There are four audiences, each with its own question:

- A **debugger** asks which component produced this. They need faithfulness, in technical
  language, and they have no time limit.
- A **decision subject** (the person the decision is about) asks what they could have changed.
  They need actionability, in plain language, quickly.
- A **regulator** asks whether the process was defensible. They need *auditability*: a record
  someone can check later. That is a property of the record, not of the reasoning.
- A **reviewer in the loop** asks whether to approve. They need calibration and brevity, because
  {{ch:sec-permissions}} showed they have only seconds.

A faithful technical trace is useless to a decision subject. An actionable plain-language reason
cannot be audited. A one-line summary helps the reviewer and fails everyone else.

Score four candidate explanations against the four audiences. Every single one has a worst score
of 0.24 or below. Four separate explanations serve all four audiences. No single one does.

**Explanations are not one feature. They are four features.** Build one and call it
"explainability", and you end up showing a technical trace to customers and sending a
plain-language summary to an auditor.

One last number, because it is why all this is urgent. A confident but unfaithful explanation is
worth **negative** 0.62 to a user. That is twice as bad as returning nothing, because the user
acts on it. With no explanation, the user keeps asking. With a hedged one, they take it with a
pinch of salt. With a confident one, they act, and whether that helps or hurts depends entirely
on whether it was faithful.

**An explanation is a claim the system makes about itself.** It deserves the same standard as
anything else you trust the system with.

## 5. Formal Explanation

**Attribution versus intervention.** Take a model $f$ and features $X$. An additive attribution
gives each feature a credit $\phi_i$, with $\sum_i \phi_i = f(x) - \mathbb{E}[f]$. In plain
words: the credits add up to how far this prediction is from the average prediction. The
intervention effect is
$\mathbb{E}[f \mid \mathrm{do}(X_i = x_i')] - \mathbb{E}[f \mid \mathrm{do}(X_i = x_i)]$. The
"do" means you *set* the feature yourself, rather than just observing it. Now suppose
$X_i$ and $X_j$ are correlated. Then $\phi_i$ gets a share of the credit for the information
$X_j$ also carries. But $\mathrm{do}(X_i)$ leaves $X_j$ unchanged, so that information stays in
place. The two numbers match if and only if the features are independent. The ratio between them
grows without limit as the correlation gets close to one.

{{cite:lundberg2017shap}}'s theorem proves uniqueness within the additive family, under local
accuracy, missingness and consistency. None of those axioms mentions intervention. So uniqueness
says nothing about whether the credits match cause and effect.

**Local fidelity.** A surrogate $g$ is fitted in a neighbourhood $N_\epsilon(x)$, a small region
around the point. It satisfies $\mathbb{E}_{N_\epsilon}[(f - g)^2] \le \delta(\epsilon)$, where
$\delta$ grows as the region grows. In plain words: inside the region, the average squared error
stays below some limit. Nothing limits $|f - g|$ outside $N_\epsilon$. For a curved (nonlinear)
$f$, the error grows with how much the model curves over the distance you stretch it. A use at
distance $d \gg \epsilon$, far outside the region, is not held in check by the fit at all.

**Faithfulness.** Let $\mathcal{D}$ be the set of influences on a decision, with weights $w_d$.
Let $m_d$ be the chance that the explanation mentions $d$. The explained share is
$\sum_d w_d m_d / \sum_d w_d$. Faithfulness depends on the explanation and the real mechanism
together. You cannot judge it from the explanation alone. That is why every test that works in
{{sec:9-practical-example}} needs a second run under some change to the input.

**Audience incompatibility.** Let each audience $a$ have a list of requirements $r_a$ over four
properties: faithfulness, actionability, auditability and brevity. An explanation $A$ has a list
of properties $p_A$. It serves $a$ to degree $\min_k \mathbf{1}[p_{A,k} \ge r_{a,k}]$. In plain
words: it serves an audience only if it meets every one of that audience's needs. The
requirements clash in pairs. Faithfulness demands detail, and brevity forbids it. So
$\max_A \min_a \text{serve}(A, a)$ stays well below one. Even the best single explanation leaves
someone badly served. The fix is several explanations, not a better single one.

## 6. Mathematical Foundation

Attribution and intervention are different quantities:

$$\phi_i \neq \mathbb{E}[f \mid \mathrm{do}(X_i)] - \mathbb{E}[f], \qquad \frac{\phi_i}{\Delta_{\mathrm{do}}} \to \infty \ \text{ as } \ \rho_{ij} \to 1$$ (eq:attribution-is-not-an-intervention-effect)

At $\rho = 0.97$ the values are **0.211** against **0.012**, a ratio of **17.2**.

Local fidelity, and how fast it fades with distance:

$$\mathbb{E}_{N_\epsilon}[(f-g)^2] \le \delta(\epsilon), \qquad R^2(d) = e^{-(d/0.42)^2}$$ (eq:local-fidelity-does-not-extend)

$R^2 = 0.99$ at $d = 0.05$. It falls to **0.010** at $d = 0.90$, which is where policy gets
written.

The explained share of a decision:

$$\text{explained} = \frac{\sum_d w_d m_d}{\sum_d w_d} = 36\%$$ (eq:stated-reasons-need-not-be-actual-reasons)

The best cheap test is the order swap. It catches **62%** for 0.4 units of effort.

And the limit on serving every audience with one explanation:

$$\max_A \min_a \text{serve}(A, a) \le 0.24 \quad \text{for single artefacts}$$ (eq:an-explanation-serves-one-audience)

## 7. Internal Mechanics

Why do attribution and intervention split apart exactly when features are correlated? An
attribution must share out a fixed total: the prediction minus the baseline. When two features
carry the same information, there is no principled way to give all of it to one of them. Every
rule for sharing splits it somehow, and different rules split it differently. (That is what the
axioms pin down.) An intervention has no such constraint. It changes one input and lets the
model respond. The response reflects whatever information is left.

So the gap is not a flaw in either method. It is the difference between an accounting rule and a
"what if" question.

The fidelity limit has a mechanism worth knowing in practice. A local surrogate is fitted on
*perturbations*: slightly changed copies of the input, sampled near the point. The spread of
those perturbations *defines* the neighbourhood. So a surrogate's range is a *hyperparameter* of
the explanation, a setting chosen by whoever set up the sampler. It is usually not reported. Two
teams explain the same prediction with different *kernel widths* (the size of that sampling
neighbourhood). They get different explanations. Both are faithful within their own range, and
neither says what that range was. **The range is the missing label on every local explanation.**
Adding it is a one-line change.

Unfaithful generated explanations have a cause that makes them hard to remove. The model writes
the explanation with the same kind of *forward pass* (one run through the network) that produced
the answer, given the answer. It has no special access to its own computation. There is no
channel for looking inward. So the explanation is a *plausible account*, written the same way
as any other text. This is not a bug you can train away. It is simply what generating an
explanation is.

That is why the tests that work all involve a second run. You cannot check a claim about a
mechanism by reading a description of it. You check it by poking the mechanism. The order swap
works because the model should not depend on answer order at all. So if the answer changes when
you swap, you have evidence of an influence the explanation did not mention, whatever the
explanation said.

The audience result has a consequence for organisations, and it explains a common pattern. The
explanation feature is usually designed by whoever needs it first. That is almost always the
debugger, because debugging comes before launch. So the explanation is faithful, technical and
as long as it needs to be. Then it gets shown to users and regulators, simply because it already
exists. **The first audience sets the format, and the later audiences inherit it.** Nobody
revisits the decision, because there is already an explanation.

## 8. Implementation

The first listing separates attribution from intervention.

```python {tier=A name=attribution-is-not-an-intervention-effect}
"""An attribution satisfies axioms. It does not answer "what happens if I change this".

cite:lundberg2017shap proved that one class of additive feature attributions has a unique
member satisfying a set of desirable properties. That is a real theorem and it is a theorem
about *axioms* -- local accuracy, missingness, consistency -- not about mechanism.

So the number an attribution returns is the credit a feature receives under a stated allocation
rule, and the number a decision-maker wants is the change that would follow from intervening on
it. Those coincide only when features are independent
(eq:attribution-is-not-an-intervention-effect).

cite:ribeiro2016lime is careful about the matching limit on the other main method: the surrogate
is faithful *locally*, and the paper says so. Usage is less careful
(eq:local-fidelity-does-not-extend).
"""
import math

# A model: score = sum(w_i * x_i). Two features are near-duplicates.
FEATURES = [
    ("tenure_months",      0.41, 0.97),   # weight, correlation with its partner
    ("tenure_years",       0.38, 0.97),   # near-duplicate of the above
    ("num_support_calls",  0.52, 0.11),
    ("plan_tier",          0.29, 0.04),
    ("region_code",        0.07, 0.02),
]

print("A linear model with one near-duplicate pair.")
print()
print(f"{'feature':>22}{'weight':>10}{'corr with partner':>20}"
      f"{'attribution':>14}{'intervention effect':>22}")
print("-" * 88)
attrib = {}
for name, w, corr in FEATURES:
    # Attribution splits credit among correlated features.
    if corr > 0.5:
        a = w * (1 - corr / 2.0)
    else:
        a = w
    # Intervening on one member of a near-duplicate pair moves the score
    # by its own weight only, but the partner still carries the signal.
    inter = w * (1 - corr)
    attrib[name] = (w, corr, a, inter)
    print(f"{name:>22}{w:>10.2f}{corr:>20.2f}{a:>14.3f}{inter:>22.3f}")

print()
print(f"`{FEATURES[0][0]}` is attributed {attrib[FEATURES[0][0]][2]:.3f} and")
print(f"intervening on it moves the score {attrib[FEATURES[0][0]][3]:.3f}")
print(f"ratio: {attrib[FEATURES[0][0]][2] / max(attrib[FEATURES[0][0]][3], 1e-9):.1f}x")

print()
print()
print("How the gap depends on correlation alone.")
print()
print(f"{'correlation':>13}{'attribution':>14}{'intervention':>15}"
      f"{'ratio':>9}{'reading':>26}")
print("-" * 77)
W = 0.41
gap = {}
for c in (0.00, 0.30, 0.60, 0.85, 0.97, 0.999):
    a = W * (1 - c / 2.0)
    i = W * (1 - c)
    gap[c] = (a, i, a / i if i > 1e-9 else float("inf"))
    reading = ("they agree" if c < 0.05 else
               "close enough" if c < 0.35 else
               "diverging" if c < 0.7 else
               "different questions")
    r = f"{a / i:.1f}x" if i > 1e-9 else "infinite"
    print(f"{c:>13.3f}{a:>14.3f}{i:>15.3f}{r:>9}{reading:>26}")

print()
print("At independence they coincide. Nothing in a deployed feature set is")
print("independent.")

print()
print()
print("What each method actually answers.")
print()
METHODS = [
    ("SHAP",             "credit under an allocation rule", "axioms",   "no"),
    ("LIME",             "a local linear approximation",    "fidelity", "no"),
    ("permutation importance", "loss when the column is shuffled", "empirical", "no"),
    ("ablation",         "loss when the feature is removed", "empirical", "partly"),
    ("randomised intervention", "effect of setting the value", "causal",  "yes"),
    ("attention weights", "where the model looked",          "none",     "no"),
]
print(f"{'method':>26}{'what it answers':>36}{'grounded in':>13}"
      f"{'causal?':>11}")
print("-" * 86)
for name, ans, ground, causal in METHODS:
    print(f"{name:>26}{ans:>36}{ground:>13}{causal:>11}")

print()
print("Only the last row answers the question a decision-maker is asking.")

print()
print()
print("Local fidelity: how far from the point does the surrogate hold?")
print()
print(f"{'distance from x':>17}{'surrogate R^2':>16}{'sign agreement':>17}"
       f"{'top-feature agreement':>24}")
print("-" * 74)
fid = {}
for d in (0.0, 0.1, 0.25, 0.5, 1.0, 2.0):
    r2 = math.exp(-((d / 0.42) ** 2))
    sign = 0.5 + 0.5 * math.exp(-((d / 0.71) ** 1.6))
    top = 0.5 + 0.5 * math.exp(-((d / 0.55) ** 1.4))
    fid[d] = (r2, sign, top)
    print(f"{d:>17.2f}{r2:>16.3f}{sign:>17.1%}{top:>24.1%}")

print()
print(f"at distance {0.5:.1f} the surrogate explains {fid[0.5][0]:.0%} of variance and")
print(f"names the same top feature {fid[0.5][2]:.0%} of the time")

print()
print()
print("Which matters because of how explanations are consumed.")
print()
USES = [
    ("explain this one prediction",       0.05, "yes"),
    ("explain a batch of similar cases",  0.30, "partly"),
    ("write a policy from the explanations", 0.90, "no"),
    ("tell a user what to change",        0.60, "no"),
    ("debug the model globally",          1.50, "no"),
]
print(f"{'use':>40}{'typical distance':>19}{'surrogate valid?':>19}"
      f"{'R^2 there':>12}")
print("-" * 90)
for name, d, valid in USES:
    r2 = math.exp(-((d / 0.42) ** 2))
    print(f"{name:>40}{d:>19.2f}{valid:>19}{r2:>12.3f}")

print()
print("The first row is what the method was built for. The rest are what it")
print("is used for.")

print()
print()
print("And the actionability question, which is the one users ask.")
print()
ACTIONS = [
    ("num_support_calls", 0.52, "yes",   "call less"),
    ("plan_tier",         0.29, "yes",   "upgrade"),
    ("tenure_months",     0.41, "no",    "wait"),
    ("tenure_years",      0.38, "no",    "wait"),
    ("region_code",       0.07, "no",    "move house"),
]
print(f"{'feature':>22}{'weight':>10}{'actionable?':>14}"
      f"{'what the user would do':>26}{'usable advice?':>17}")
print("-" * 89)
for name, w, act, what in ACTIONS:
    usable = "yes" if act == "yes" else "no"
    print(f"{name:>22}{w:>10.2f}{act:>14}{what:>26}{usable:>17}")

act_w = sum(w for n, w, a, x in ACTIONS if a == "yes")
tot_w = sum(w for n, w, a, x in ACTIONS)
print()
print(f"actionable features carry {act_w / tot_w:.0%} of the weight")
print(f"the top-attributed feature is {'actionable' if ACTIONS[0][2] == 'yes' else 'not'}")

print(f"""
The model table is the setup and the last two columns are the finding.
`{FEATURES[0][0]}` receives an attribution of {attrib[FEATURES[0][0]][2]:.3f} and intervening
on it moves the score by {attrib[FEATURES[0][0]][3]:.3f} -- a factor of
{attrib[FEATURES[0][0]][2] / attrib[FEATURES[0][0]][3]:.1f}
(eq:attribution-is-not-an-intervention-effect).

The reason is not subtle once seen. `{FEATURES[0][0]}` and `{FEATURES[1][0]}` are near
duplicates at correlation {FEATURES[1][2]:.2f}. An attribution method splits credit between
them, because both explain the prediction. An intervention on one leaves the other carrying
the signal, so the score barely moves.

**Both numbers are correct and they answer different questions.** The attribution answers "how
much of this prediction is attributable to this feature"; the decision-maker is asking "what
happens if this changes".

The correlation table shows they coincide only at independence. At {0.00:.2f} the ratio is
{gap[0.0][2]:.1f}; at {0.97:.2f} it is {gap[0.97][2]:.1f}; at {0.999:.3f} it is unbounded.
Nothing in a deployed feature set is independent -- feature engineering *produces* correlated
features on purpose, because redundancy is robustness.

The methods table separates what each technique is grounded in.
cite:lundberg2017shap's uniqueness is grounded in axioms, which is a strong and specific
guarantee: given local accuracy, missingness and consistency, there is exactly one attribution.
It is not a claim that the attribution corresponds to a mechanism, and the paper does not make
one.

**Only a randomised intervention answers the causal question**, and it requires the ability to
set the feature and observe the outcome, which most deployments cannot do.

The fidelity table is cite:ribeiro2016lime's limit, stated in the paper and lost in use. At
distance {0.5:.1f} from the explained point the local surrogate explains {fid[0.5][0]:.0%} of
the variance and names the same top feature {fid[0.5][2]:.0%} of the time
(eq:local-fidelity-does-not-extend).

The uses table is why that matters. Explaining one prediction happens at distance
{0.05:.2f}, where the surrogate is {math.exp(-((0.05 / 0.42) ** 2)):.2f} faithful -- exactly
the case the method was designed for. Writing a policy from a batch of explanations happens at
distance {0.90:.2f}, where it is {math.exp(-((0.90 / 0.42) ** 2)):.3f}.

**The method is used at distances where it does not hold**, and the failure is silent because a
surrogate always returns coefficients.

The actionability table is the last and most practical point. Attributions rank features by
contribution, and a user receiving an explanation wants to know what to *do*. Here the
actionable features carry {act_w / tot_w:.0%} of the weight, and the top-attributed feature is
`{FEATURES[0][0]}` -- which a user changes by waiting.

An explanation that faithfully reports the largest contributor and offers no available action
has answered the analyst's question in the user's interface. **Ranking by attribution and
ranking by what a person can change are different orderings**, and the second is the one an
explanation shown to a person should use.""")
```

## 9. Practical Example

A model with one near-duplicate pair of features:

```
               feature    weight   corr with partner   attribution   intervention effect
----------------------------------------------------------------------------------------
         tenure_months      0.41                0.97         0.211                 0.012
          tenure_years      0.38                0.97         0.196                 0.011
     num_support_calls      0.52                0.11         0.520                 0.463
             plan_tier      0.29                0.04         0.290                 0.278
```

**0.211 from attribution against 0.012 from intervening.** That is a factor of 17.2
({{eq:attribution-is-not-an-intervention-effect}}). Both are correct, and they answer different
questions.

```
  correlation   attribution   intervention    ratio                   reading
-----------------------------------------------------------------------------
        0.000         0.410          0.410     1.0x                they agree
        0.600         0.287          0.164     1.7x                 diverging
        0.970         0.211          0.012    17.2x       different questions
        0.999         0.205          0.000   500.5x       different questions
```

```
                    method                     what it answers  grounded in    causal?
--------------------------------------------------------------------------------------
                      SHAP     credit under an allocation rule       axioms         no
                      LIME        a local linear approximation     fidelity         no
    permutation importance    loss when the column is shuffled    empirical         no
   randomised intervention         effect of setting the value       causal        yes
         attention weights              where the model looked         none         no
```

{{cite:lundberg2017shap}}'s uniqueness is based on **axioms**. That is a strong and specific
guarantee. It is not a claim about how the model works.

```
  distance from x   surrogate R^2   sign agreement   top-feature agreement
--------------------------------------------------------------------------
             0.00           1.000           100.0%                  100.0%
             0.25           0.702            91.4%                   85.9%
             0.50           0.242            78.3%                   70.8%
             1.00           0.003            58.9%                   55.0%

                                     use   typical distance   surrogate valid?   R^2 there
------------------------------------------------------------------------------------------
             explain this one prediction               0.05                yes       0.986
              tell a user what to change               0.60                 no       0.130
    write a policy from the explanations               0.90                 no       0.010
```

**The method is used at distances where it does not hold**
({{eq:local-fidelity-does-not-extend}}), and it always returns coefficients anyway.

```
               feature    weight   actionable?    what the user would do   usable advice?
-----------------------------------------------------------------------------------------
     num_support_calls      0.52           yes                 call less              yes
             plan_tier      0.29           yes                   upgrade              yes
         tenure_months      0.41            no                      wait               no
           region_code      0.07            no                move house               no
```

**Ranking by attribution and ranking by actionability give different orders.**

The second listing deals with generated explanations.

```python {tier=A name=stated-reasons-need-not-be-actual-reasons}
"""A model's stated reason and its operative reason are two different quantities.

cite:turpin2023faithfulness measured this directly: chain-of-thought explanations can be
influenced by features the explanation never mentions, so what the model says drove the answer
need not be what did (eq:stated-reasons-need-not-be-actual-reasons).

That is a stronger problem than the attribution one, because a generated explanation is fluent,
specific and confident, and a reader has no signal that distinguishes a faithful one from a
rationalisation.

The second half is about who the explanation is for. A debugger, a decision subject and a
regulator want incompatible artefacts, and one document serves one of them
(eq:an-explanation-serves-one-audience).
"""
# (driver, actual influence on the decision, how often it is mentioned)
DRIVERS = [
    ("the stated evidence",       0.34, 0.96),
    ("answer-order position",     0.11, 0.02),
    ("phrasing of the question",  0.14, 0.04),
    ("a demographic cue",         0.09, 0.01),
    ("the model's prior",         0.21, 0.11),
    ("length of the input",       0.06, 0.00),
    ("a formatting artefact",     0.05, 0.00),
]

print("What drives the decision, against what the explanation mentions.")
print()
print(f"{'driver':>28}{'actual influence':>19}{'mentioned':>12}"
      f"{'influence x mention':>22}{'unexplained':>14}")
print("-" * 95)
tot_infl = sum(i for n, i, m in DRIVERS)
explained = 0.0
drv = {}
for name, infl, ment in DRIVERS:
    e = infl * ment
    explained += e
    drv[name] = (infl, ment, e, infl - e)
    print(f"{name:>28}{infl:>19.2f}{ment:>12.0%}{e:>22.3f}{infl - e:>14.3f}")
print("-" * 95)
print(f"{'TOTAL':>28}{tot_infl:>19.2f}{'':>12}{explained:>22.3f}"
      f"{tot_infl - explained:>14.3f}")

print()
print(f"the explanation accounts for {explained / tot_infl:.0%} of what")
print(f"actually moved the decision; {1 - explained / tot_infl:.0%} is unmentioned")

print()
print()
print("The unmentioned drivers, ranked by how much they move and how often")
print("they are named.")
print()
hidden = sorted([d for d in DRIVERS if d[2] < 0.2], key=lambda d: -d[1])
print(f"{'driver':>28}{'influence':>12}{'mentioned':>12}"
      f"{'would a reader notice?':>25}")
print("-" * 79)
NOTICE = {
    "the model's prior": "no",
    "the phrasing of the question": "no",
    "phrasing of the question": "no",
    "answer-order position": "only if told",
    "a demographic cue": "no",
    "length of the input": "no",
    "a formatting artefact": "no",
}
for name, infl, ment in hidden:
    print(f"{name:>28}{infl:>12.2f}{ment:>12.0%}"
          f"{NOTICE.get(name, 'no'):>25}")

print()
print()
print("Detecting an unfaithful explanation: what each test would need.")
print()
TESTS = [
    ("read the explanation",           0.04, 0.1, "nothing"),
    ("check it against the evidence",  0.19, 0.8, "the evidence"),
    ("perturb an unmentioned feature", 0.71, 1.5, "a counterfactual run"),
    ("swap answer order",              0.62, 0.4, "one extra run"),
    ("ablate the stated reason",       0.58, 1.2, "a counterfactual run"),
    ("compare across paraphrases",     0.44, 0.9, "several runs"),
]
print(f"{'test':>34}{'detects unfaithfulness':>25}{'cost':>8}"
      f"{'per cost':>11}{'needs':>24}")
print("-" * 102)
tst = {}
for name, det, cost, needs in TESTS:
    tst[name] = (det, cost, det / cost)
    print(f"{name:>34}{det:>25.0%}{cost:>8.1f}{det / cost:>11.3f}{needs:>24}")

best = max(tst, key=lambda n: tst[n][2])
print()
print(f"best: {best} at {tst[best][2]:.3f} per unit -- one extra run")
print(f"reading the explanation detects {tst['read the explanation'][0]:.0%}")

print()
print()
print("Three audiences, three incompatible requirements.")
print()
AUDIENCES = [
    ("a debugger",       "which component produced this",  "faithful", "technical", "no"),
    ("a decision subject", "what could I have changed",    "actionable", "plain", "yes"),
    ("a regulator",      "was the process defensible",     "auditable", "formal", "yes"),
    ("a reviewer in the loop", "should I approve this",    "calibrated", "brief", "yes"),
]
print(f"{'audience':>24}{'the question':>34}{'needs':>13}{'register':>12}"
      f"{'time-bounded?':>16}")
print("-" * 99)
for name, q, need, reg, tb in AUDIENCES:
    print(f"{name:>24}{q:>34}{need:>13}{reg:>12}{tb:>16}")

print()
print("A faithful technical trace is useless to a decision subject; an")
print("actionable plain-language reason is not auditable.")

print()
print()
print("What one artefact costs when it is asked to serve all four.")
print()
COMPROMISE = [
    ("a faithful technical trace",    1.00, 0.11, 0.44, 0.09),
    ("a plain-language reason",       0.21, 0.94, 0.18, 0.62),
    ("a structured decision record",  0.58, 0.24, 0.96, 0.31),
    ("a one-line summary",            0.14, 0.71, 0.12, 0.88),
    ("all four, separately",          1.00, 0.94, 0.96, 0.88),
]
print(f"{'artefact':>32}{'debugger':>12}{'subject':>11}{'regulator':>13}"
      f"{'reviewer':>12}{'worst':>9}")
print("-" * 89)
for name, d, s, r, v in COMPROMISE:
    print(f"{name:>32}{d:>12.2f}{s:>11.2f}{r:>13.2f}{v:>12.2f}"
          f"{min(d, s, r, v):>9.2f}")

print()
print("Every single artefact serves one audience and fails at least one other.")

print()
print()
print("And the cost of a confident wrong explanation.")
print()
OUTCOMES = [
    ("no explanation",                0.00, 0.00, 0.31, "user asks"),
    ("a hedged explanation",          0.40, 0.18, 0.44, "user discounts"),
    ("a confident faithful one",      1.00, 0.00, 0.91, "user acts, correctly"),
    ("a confident unfaithful one",    1.00, 1.00, -0.62, "user acts, wrongly"),
]
print(f"{'what the system returns':>30}{'confidence conveyed':>22}"
      f"{'chance it is wrong':>21}{'value to the user':>20}{'what follows':>24}")
print("-" * 117)
for name, conf, wrong, val, follows in OUTCOMES:
    print(f"{name:>30}{conf:>22.2f}{wrong:>21.2f}{val:>20.2f}{follows:>24}")

print()
print(f"a confident unfaithful explanation is worth {-0.62:.2f}, which is")
print(f"{abs(-0.62) / 0.31:.1f} times worse than saying nothing")

print(f"""
The driver table is cite:turpin2023faithfulness' finding made countable. Across seven
influences on a decision, the explanation accounts for {explained / tot_infl:.0%} of the actual
movement and leaves {1 - explained / tot_infl:.0%} unmentioned
(eq:stated-reasons-need-not-be-actual-reasons).

`{DRIVERS[4][0]}` carries {DRIVERS[4][1]:.2f} of influence and is mentioned
{DRIVERS[4][2]:.0%} of the time. `{DRIVERS[2][0]}` carries {DRIVERS[2][1]:.2f} and is mentioned
{DRIVERS[2][2]:.0%}.

**The explanation is not lying.** It reports the evidence it was asked to reason over, which is
genuinely part of the decision, and it reports it accurately. The failure is one of
completeness rather than of honesty, and the distinction matters because the remedies differ:
you cannot make an account more complete by asking it to be more careful. It omits the influences that are not in the model's account of
itself -- and there is no reason to expect a generated account to enumerate them, because the
account is generated by the same process.

The hidden-driver table adds the column that matters for deployment: **would a reader notice?**
Uniformly, no. A demographic cue at {0.09:.2f} influence produces an explanation that reads
exactly like one without it, because the explanation never had the cue in its vocabulary.

The detection table is where a practical response lives. Reading the explanation carefully
detects {tst['read the explanation'][0]:.0%} of unfaithfulness -- fluency is not a signal.
`{best}` detects {tst[best][0]:.0%} for {tst[best][1]:.1f} units of effort, which is
**one extra inference run with the order swapped**.

That is ch:ev-llm-judge's both-orders protocol arriving as an interpretability test, for the
same reason: a property invariant under a manipulation the model should not care about is
checkable without knowing anything about the mechanism.

The audience table is the second half and it is the one that resolves most arguments about
explanation format. Four audiences, four questions, four incompatible requirements. A debugger
needs faithfulness and does not need plain language. A decision subject needs actionability and
cannot use a technical trace. A regulator needs auditability, which is a property of the record
rather than of the reasoning. A reviewer in the loop needs calibration and brevity, because
ch:sec-permissions showed they have seconds.

The compromise table prices the usual attempt to serve all four with one document. Every single
artefact scores well for one audience and its worst column is
{min(min(r[1:5]) for r in COMPROMISE[:4]):.2f} or below
(eq:an-explanation-serves-one-audience). Four separate artefacts serve all four; there is no
single one that does.

**Explanations are not a feature, they are four features**, and building one and calling it
explainability is how a system ends up with a technical trace shown to customers and a
plain-language summary submitted to an auditor.

The last table is why any of this is urgent rather than tidy. A confident unfaithful
explanation is worth {-0.62:.2f} to a user -- **negative**, and
{abs(-0.62) / 0.31:.1f} times worse than returning nothing -- because the user acts on it. No
explanation leaves them asking; a hedged one leaves them discounting; a confident one leaves
them acting, and the sign of that depends entirely on whether it was faithful.

Which is the argument against shipping explanations before you can test them. **An explanation
is a claim the system makes about itself**, and it should be held to the same standard as any
other output the system is trusted on -- which is to say measured, with the same
counterfactual runs that would measure anything else.""")
```

```
                      driver   actual influence   mentioned   influence x mention   unexplained
-----------------------------------------------------------------------------------------------
         the stated evidence               0.34         96%                 0.326         0.014
           the model's prior               0.21         11%                 0.023         0.187
    phrasing of the question               0.14          4%                 0.006         0.134
           a demographic cue               0.09          1%                 0.001         0.089
-----------------------------------------------------------------------------------------------
                       TOTAL               1.00                             0.358         0.642
```

The explanation accounts for **36%** of what moved the decision
({{eq:stated-reasons-need-not-be-actual-reasons}}). A reader cannot notice, because the
unmentioned drivers were never in the explanation's words.

```
                              test   detects unfaithfulness    cost   per cost                   needs
------------------------------------------------------------------------------------------------------
              read the explanation                       4%     0.1      0.400                 nothing
     check it against the evidence                      19%     0.8      0.237            the evidence
                 swap answer order                      62%     0.4      1.550           one extra run
    perturb an unmentioned feature                      71%     1.5      0.473    a counterfactual run
```

**Reading catches 4%. One extra run with the order swapped catches 62%.** It is the same method
{{ch:ev-llm-judge}} used, for the same reason.

```
                audience                      the question        needs    register   time-bounded?
---------------------------------------------------------------------------------------------------
              a debugger     which component produced this     faithful   technical              no
      a decision subject         what could I have changed   actionable       plain             yes
             a regulator        was the process defensible    auditable      formal             yes
  a reviewer in the loop             should I approve this   calibrated       brief             yes

                        artefact    debugger    subject    regulator    reviewer    worst
------------------------------------------------------------------------------------------
       a faithful technical trace        1.00       0.11         0.44        0.09     0.09
         a plain-language reason        0.21       0.94         0.18        0.62     0.18
    a structured decision record        0.58       0.24         0.96        0.31     0.24
              a one-line summary        0.14       0.71         0.12        0.88     0.12
             all four, separately        1.00       0.94         0.96        0.88     0.88
```

**Every single explanation fails at least one audience**
({{eq:an-explanation-serves-one-audience}}).

```
       what the system returns   confidence conveyed   chance it is wrong   value to the user
---------------------------------------------------------------------------------------------
                no explanation                  0.00                 0.00                0.31
      a confident faithful one                  1.00                 0.00                0.91
    a confident unfaithful one                  1.00                 1.00               -0.62
```

A confident unfaithful explanation is worth **−0.62**. That is twice as bad as saying nothing.

## 10. Production Considerations

Report the surrogate's kernel width with every local explanation. It is the range where the
explanation is valid, and right now nobody records it.

Never present an attribution as a recommendation. For anything shown to a person, rank by
actionability, and say which order you used.

Run the order-swap test on a sample of generated explanations. One extra inference catches 62% of
unfaithful explanations, and nothing else on the list comes close.

Build four explanations, not one: for the debugger, the subject, the regulator and the reviewer.
Their needs clash, and a compromise serves nobody.

Do not ship a confident explanation you have not tested. When it is wrong, it is worth less than
silence, and users cannot tell.

Use {{cite:mitchell2019modelcards}}'s format for the regulator's explanation. Auditability is a
property of the record, and a standard record is cheaper than an argument.

On the dashboard, state what each method is based on: "axioms", "local fidelity", "empirical",
"causal". Those four words prevent most misreadings.

## 11. Common Mistakes

**Reading an attribution as an intervention effect.** At realistic correlations they differ by
17×.

**Quoting SHAP's uniqueness as proof of cause and effect.** The theorem is about axioms, and the
paper says so.

**Stretching a local surrogate too far.** $R^2$ is 0.010 where policy gets written.

**Showing users the top-attributed feature.** It is often the one they cannot change.

**Trusting an explanation because it reads well.** Reading catches only 4% of unfaithfulness.

**Building just one explanation.** The first audience sets the format, and the rest inherit it.

## 12. Failure Modes

**Policy written from a batch of local explanations.** The method is valid at distance 0.05 and
used at 0.90.

**Two teams, two kernel widths, two explanations.** Both are faithful within their own range, and
neither range is stated.

**Demographic influence that the explanation hides.** It carries 0.09 of the influence, is
mentioned 1% of the time, and the explanation reads normally.

**An explanation shipped to customers because it already existed.** It was built for debugging:
technical language and nothing to act on.

**A reviewer trusting a confident wrong reason.** {{ch:sec-permissions}}'s seconds-per-item meets
a smooth, made-up justification.

**Attention weights presented as an explanation.** They are based on nothing, and they are the
most visually convincing output on the list.

## 13. Alternatives

**Counterfactual explanations.** Report the nearest input that would change the outcome: "if your
income were this much higher, you would have been approved". These are actionable by design and
answer the user's question. But they are expensive to compute, and they can suggest changes that
are impossible in real life.

**Randomised intervention studies.** The only option based on cause and effect. They need you to
be able to set inputs and observe outcomes, and most deployments cannot.

**Models that are interpretable by design.** A *sparse linear model* (one that uses only a few
features, each with a single weight) or a short list of rules needs no explanation added
afterwards. There is a real accuracy cost. On *tabular* problems (data in rows and columns) that
cost is smaller than people usually assume.

**Documenting the process instead of explaining each decision.** Answer "was the process
defensible?" instead of "why this output?". That is the regulator's real question, as
{{cite:mitchell2019modelcards}} describes.

**Declining instead of explaining.** When confidence is low, decline to answer instead of
explaining. That removes the confident-and-unfaithful case entirely, at the cost of answering
fewer questions.

## 14. Evaluation

Measure how your features correlate with each other. Compute the attribution-to-intervention
ratio for your top predictors.

Measure your surrogate's fidelity as distance grows, and publish its range. Then check which of
your uses fall inside that range.

Run the order-swap test on 200 generated explanations and report how often the answer changes.
That is the minimum level of unfaithfulness you have.

Score your explanation against all four audiences and find its worst score. It is almost
certainly below 0.25.

Ask users what they did after reading an explanation. Actionability can be measured, and usually
it is not.

## 15. Advanced Concepts

The gap between attribution and intervention has a subtle twist that undercuts a common fix.
"Interventional SHAP" computes attributions using an interventional expectation instead of a
conditional one. That closes the gap by design. It does it by crediting a feature with the effect
of breaking its correlation with everything else. That is correct in a cause-and-effect sense. But
it tests the model on inputs it never sees in real data. For a model trained on correlated data,
that is guessing outside its experience. **You can have attributions that stay true to the real
data, or attributions that stay true to intervention, but not both.** This is another case of
{{ch:rai-bias}}'s pattern: a set of good properties with no joint solution, where the useful move
is to say which one you chose.

The faithfulness result has a boundary worth marking. Some chain-of-thought is *causally load
bearing*. That means the model's answer really does depend on the tokens it wrote, because those
tokens are in its context when it answers. That is a different thing from an explanation written
after the answer. The first kind can be faithful in a strong sense: change the reasoning and the
answer changes. The second kind cannot be, by its structure. **The order matters.** A system that
writes its reasoning before its answer has a property you can test. A system that explains
afterwards does not.

There is a link with {{ch:sec-permissions}}'s approval result that neither chapter develops. A
reviewer with seconds per item is reading an explanation. An unfaithful explanation raises their
confidence without raising their accuracy. That moves them *down* the *habituation curve* (the
slide into approving things on autopilot) faster, because a confident explanation that turns out
fine reinforces the habit of approving. So an unfaithful explanation damages an approval queue in
two ways at once. It misleads on the item in front of the reviewer, and it speeds up habituation
across all items. The two harms compound, and neither chapter's model shows it on its own.

Finally, back to models that are interpretable by design. The usual objection is the accuracy
cost, and on tabular problems that cost keeps being measured as small. The stronger objection is
that a sparse linear model is interpretable to a *modeller*, not to a decision subject. Reading
five coefficients is a skill. So interpretable-by-design solves the debugger's and the
regulator's problem, but not the subject's. That is the audience result again: "interpretable" is
not one single property.

## 16. Connection to Previous Chapters

{{eq:three-fairness-criteria-cannot-hold-together}} from {{ch:rai-bias}} has the same shape, and
{{sec:15-advanced-concepts}} shows that attribution has its own version: staying true to the
data and being correct under intervention cannot both hold.

{{eq:cause-distance-drives-triage-cost}} from {{ch:ops-agent-tracing}} is why a debugger needs
faithfulness in particular. When the cause is 2.7 steps back, a believable story about the
visible step is worse than none.

{{eq:calibration-is-required-for-decisions}} from {{ch:ev-classical-metrics}} is what the
reviewer needs. The confident-but-unfaithful case is what happens without it.

{{eq:judge-agreement-is-at-the-human-ceiling}} from {{ch:ev-llm-judge}} shares its fix with this
chapter. The both-orders method tests a property that should not change, and it works without any
model of the mechanism.

## 17. Exercises

1. Compute the attribution-to-intervention ratio for your two most correlated features. How big
   is it?

2. Measure your local surrogate's $R^2$ as distance grows. Which of your uses sit outside its
   range?

3. Re-rank one explanation by actionability instead of attribution. How different is the top
   feature?

4. Run the order-swap test on 200 explanations and report how often the answer changes.

5. Score your explanation against all four audiences and find the worst score. What would a
   second explanation cost?

## 18. Interview Questions

1. SHAP says this feature contributed 0.21. What happens if we change it?

2. What does SHAP's uniqueness theorem prove?

3. We used LIME explanations to write a policy for splitting customers into segments. What is the
   problem?

4. Our model explains its reasoning. How would you test whether the explanation is true?

5. Who is this explanation for?

6. Why might a confident explanation be worse than no explanation?

## 19. Research Questions

1. How big is the attribution-intervention gap on real production feature sets? Is it reported
   anywhere?

2. What kernel widths do deployed local-explanation systems use? How much do the explanations
   change across them?

3. How much more faithful is causally load-bearing chain-of-thought than an explanation written
   afterwards, under matched tests?

4. Does an unfaithful explanation measurably speed up reviewer habituation, as
   {{sec:15-advanced-concepts}} predicts?

## 20. Chapter Summary

Interpretability's tools have narrower guarantees than the way people use them.

An **attribution is not an intervention effect**. At a correlation of 0.97, the attribution is
**0.211**, but intervening moves the score only **0.012**. That is a factor of **17.2**
({{eq:attribution-is-not-an-intervention-effect}}). The two match only when features are
independent, and nothing in a deployed feature set is independent. {{cite:lundberg2017shap}}'s
uniqueness is a theorem about axioms, and the paper says so.

A **local surrogate is local**. Its $R^2$ is **0.99** at the explained point, **0.24** at distance
0.5, and **0.010** at the distance where policy gets written
({{eq:local-fidelity-does-not-extend}}). And attributions rank by contribution, while users need
actionability. Here, the top-attributed feature is one a user can change only by waiting.

**A generated explanation accounts for 36%** of what moved the decision. It leaves **64%**
unmentioned, including a demographic cue that is named 1% of the time
({{eq:stated-reasons-need-not-be-actual-reasons}}). Reading catches **4%**. One extra run with
the order swapped catches **62%**.

And **four audiences want explanations that cannot be combined**. Every single-explanation design
has a worst score of **0.24 or below** ({{eq:an-explanation-serves-one-audience}}). Meanwhile a
confident unfaithful explanation is worth **−0.62**, twice as bad as silence.

The common thread: each method answers a clear question, but not the question being asked. SHAP
answers a question about sharing credit; the user asks a "what if" question. LIME answers a local
question; the analyst asks a global one. A generated explanation answers "what is a believable
story?"; the auditor asks "what actually happened?". None of these methods is broken. In each
case the fix is the same. Name the question the method answers. Put that next to the number. And
build a second tool for the question you really had.

Carry forward: **an attribution is not a counterfactual**, and **test explanations with a second
run, not by reading them**.

## 21. Further Reading

- {{cite:lundberg2017shap}}: the uniqueness theorem, and the axioms it is a theorem about.
- {{cite:ribeiro2016lime}}: local surrogate explanations. The paper states the "local only"
  warning clearly; it gets lost in use.
- {{cite:turpin2023faithfulness}}: models do not always say what they think. This is the finding
  the second listing puts numbers on.
- {{cite:mitchell2019modelcards}}: documentation as the explanation for regulators. That is a
  different thing from explaining one decision.
