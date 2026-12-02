---
id: ds-causation
number: 25
part: III
tier: focused
status: reviewed
requires: [ds-eda, math-covariance, math-probability]
provides: [confounding, simpsons-paradox, causal-effect, counterfactual,
           randomisation, collider-bias]
citations: [simpson1951]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the fundamental problem of causal inference. Explain why it can never
   be fixed by collecting more data.
2. Define a causal effect using potential outcomes: what would happen with the
   treatment, and what would happen without it.
3. Explain confounding precisely. Spot the confounders in a described
   situation.
4. Build an example of Simpson's paradox. Explain why no statistical rule can
   settle it.
5. Explain why randomisation lets you make a causal claim, and prove it.
6. Recognise collider bias. Explain why controlling for the wrong variable
   creates a fake association.
7. Decide which variables to adjust for, and justify your choice.
8. Say what you can and cannot conclude from observational data — data you
   watched happen, rather than data from an experiment you ran.

## 2. Why This Matters

This is the most important chapter in Part III.

Most data-science claims that turn out to be wrong share one pattern. They are
claims about cause, backed only by an association. An *association* (or
correlation) just means two things tend to move together. Here are some typical
examples:

- "Users who engage with feature X stay with us longer, so we should promote X."
- "Customers contacted by sales buy more often, so we should contact more of them."
- "The model shows that having a premium plan reduces churn." (*Churn* means
  customers leaving.)

Each of these may be true. But none of them follows from the data quoted.

The problem is not some fine statistical detail. The problem is that **the data
does not contain the information you need**. An association fits the causal
story you have in mind. It also fits the reverse story, where the effect causes
the "cause". And it fits a third story, where some other variable produces both.
To tell these stories apart you need to know how the data was generated. That
knowledge is not in the table ({{ch:ds-what-it-is}}).

Simpson's paradox {{cite:simpson1951}} shows this most sharply. It gives you two
answers. Both are correct arithmetic. They point in opposite directions. No
purely statistical rule can pick between them. What picks between them is a
claim about causal structure — about what causes what — and you have to supply
that claim yourself.

This matters for a business because acting on a causal claim costs money.
Imagine a feature that goes along with high retention only because engaged users
happen to find it. It does not *cause* anyone to stay. If you promote it, you
spend a whole product roadmap on nothing. In plain words: you pay for a cure
that does not cure.

## 3. Prerequisites

You need {{ch:math-covariance}} for correlation, and for the fact that it
measures only linear (straight-line) association. You need
{{ch:math-probability}} for conditional probability — the probability of one
thing given another. That is the language in which confounding is written. You
also need {{ch:ds-eda}} for the habit of splitting data into subgroups. This
chapter takes that habit to its logical end.

## 4. Intuitive Explanation

### 4.1 The fundamental problem

A {{term:causal-effect}} is a comparison between two things: what actually
happened, and what would have happened otherwise, **for the same unit**. A
*unit* is whatever you study — one user, one patient, one shop.

Take user $i$. Let $Y_i(1)$ be their outcome if they get the treatment. Let
$Y_i(0)$ be their outcome if they do not. The *individual causal effect* is the
difference, $Y_i(1) - Y_i(0)$.

Here is the catch: you can never see both numbers. The user either got the
treatment or did not. The other value — the {{term:counterfactual}}, meaning
"the outcome in the world that did not happen" — is gone for good. This is the
**fundamental problem of causal inference**. It is not a weakness in how you
collect data. It is a matter of logic. You cannot take the same exam twice for
the first time, once after revising and once without.

```text
                 Y(0)      Y(1)      effect
  treated user     ?        14         ?
  control user     9         ?         ?
                   ▲         ▲
              observed   observed — but never both for the same person
```

Every method in causal inference is a way to estimate an *average* effect,
even though you never see a single individual one.

### 4.2 Why comparing groups usually fails

The obvious idea is to compare treated users with untreated ones:

$$
\E[Y \mid T=1] - \E[Y \mid T=0]
$$

In words: the average outcome of people who got the treatment, minus the
average outcome of people who did not. This equals the causal effect only if
the two groups are alike in every other way. Usually they are not. The reason
is simple: **something decided who got treated**, and that something is often
linked to the outcome.

Some examples:

- Users who adopted the new feature were already more engaged.
- Customers contacted by sales were picked because they looked promising.
- Patients given the aggressive treatment were sicker to begin with.

In each case the two groups were different *before* the treatment. So the
difference you observe mixes two things: the treatment's real effect, and that
difference that was already there. It is like judging a tutor by comparing
students who chose tutoring with students who did not. The ones who chose it may
have been the keen ones all along.

### 4.3 Confounding

A {{term:confounding}} variable (a *confounder*) is one that causes both the
treatment and the outcome:

```mermaid {#fig:confounding caption="A confounder Z causes both treatment and outcome, opening a non-causal path between them. The observed association mixes the true effect with the path through Z."}
graph LR
  Z[Z: engagement] --> T[T: uses feature X]
  Z --> Y[Y: retention]
  T -->|the effect we want| Y
  style Z fill:#fde68a,stroke:#ca8a04
```

Now the association between $T$ (treatment) and $Y$ (outcome) has two sources.
One is the causal arrow $T \to Y$ — the real effect. The other is the
**back-door path** $T \leftarrow Z \to Y$. This is a route from treatment to
outcome that goes "backwards" through the confounder. The correlation you
observe adds the two together. No amount of extra data can pull them apart
unless you know that $Z$ exists.

If you can measure $Z$, you can *adjust* for it. That means you compare treated
and untreated users *within* the same level of engagement — high-engagement
users with high-engagement users, low with low. If you cannot measure it, or do
not know it exists, your estimate is biased by an amount you cannot know. In
plain words: your answer is off, and you cannot tell by how much.

### 4.4 Three explanations for every correlation

Whenever $X$ and $Y$ are associated, at least four explanations are possible.
(The heading says three because coincidence is often forgotten — but you should
always count it.)

1. $X$ causes $Y$ — the one you had in mind.
2. $Y$ causes $X$ — this is *reverse causation*. Do people buy more because
   they are loyal? Or do they become loyal because they bought more?
3. $Z$ causes both — confounding.
4. Coincidence, or the way people were selected into the sample
   ({{ch:ds-collection}}).

The data fits all four equally well. To rule out the other three you need one
of two things. Either you run an experiment, or you make an argument from how
the world works.

## 5. Formal Explanation

### 5.1 Potential outcomes

For each unit $i$, define two *potential outcomes*: $Y_i(1)$ and $Y_i(0)$. The
**average treatment effect** (ATE) is the average of the individual effects
across everyone:

$$
\text{ATE} = \E[Y(1) - Y(0)] = \E[Y(1)] - \E[Y(0)]
$$ (eq:ate)

The second step uses *linearity of expectation* ({{ch:math-random-vars}}): the
average of a difference equals the difference of the averages. Notice something
striking. This works even though you never see both terms for the same unit.
You only need each average on its own.

The difference in means that you actually observe is

$$
\Delta_{\text{obs}} = \E[Y \mid T=1] - \E[Y \mid T=0]
  = \E[Y(1) \mid T=1] - \E[Y(0) \mid T=0]
$$ (eq:observed-difference)

The second equals sign uses an assumption called **consistency**. It says: for
a unit that was treated, the outcome you see is its treated potential outcome.
In plain words, what happened is one of the two "what ifs" — the one that came
true.

Now add and subtract the same quantity, $\E[Y(0) \mid T=1]$. This does not
change the value, but it splits the observed difference into two meaningful
parts:

$$
\Delta_{\text{obs}} =
\underbrace{\E[Y(1) - Y(0) \mid T=1]}_{\text{effect on the treated}}
+ \underbrace{\E[Y(0) \mid T=1] - \E[Y(0) \mid T=0]}_{\text{selection bias}}
$$ (eq:causal-decomposition)

{{eq:causal-decomposition}} is the central identity of this chapter. Read it
term by term.

- The first term is the *effect on the treated*: how much the treatment changed
  things for the people who actually got it.
- The second term compares the *untreated* outcomes of the two groups. It asks:
  how would the two groups have differed even if nobody had been treated? This
  is called *selection bias*.

The selection-bias term is zero exactly when the groups are comparable.
Confounding is what makes it nonzero. In plain words: what you observe equals
the real effect plus "how different these groups were anyway".

### 5.2 Why randomisation works

{{term:randomisation}} means assigning $T$ by a coin flip, with no link to
anything else about the unit. Formally:

$$
T \perp \{Y(0), Y(1)\}
$$ (eq:ignorability)

This says treatment is *independent* of the potential outcomes. Knowing whether
someone was treated tells you nothing about how they would have turned out
either way. So

$$
\E[Y(0) \mid T=1] = \E[Y(0) \mid T=0] = \E[Y(0)]
$$ (eq:randomisation-consequence)

and the selection-bias term in {{eq:causal-decomposition}} is exactly zero. The
observed difference *is* the average treatment effect.

> IMPORTANT: The power of randomisation is that {{eq:ignorability}} holds for
> **unmeasured** variables too. You do not need to know what the confounders
> are. You do not even need to know that they exist. The coin does not look at
> anything, so it cannot be biased by anything. This is why a randomised
> experiment is a different *kind* of evidence from any observational analysis,
> however clever — and why {{ch:ds-experiments}} exists.

### 5.3 Adjustment, and what it requires

Suppose you cannot randomise. You can still identify the effect — **if** you
can measure every confounder. The required assumption is called *conditional
ignorability*: $T \perp \{Y(0), Y(1)\} \mid Z$. In words: once you know the confounders,
treatment tells you nothing more about the potential outcomes. Under this
assumption, the *adjustment formula* gives

$$
\E[Y(t)] = \sum_{z} \E[Y \mid T=t, Z=z]\,\Prob(Z=z)
$$ (eq:adjustment-formula)

Here is the recipe in plain steps:

1. Split the data into strata (groups) by the value of $Z$.
2. Compare treated and untreated *within* each stratum.
3. Average those strata, weighted by how common each stratum is in the *whole
   population*.

Do *not* weight by how common each stratum is within each treatment group. That
is exactly the mistake that produces Simpson's paradox.

The assumption cannot be tested. "I measured all the confounders" is a claim
about the world. No check you run on the data can prove it. It is like saying
"I packed everything I need for the trip" — you only find out when something is
missing.

### 5.4 Colliders: when adjusting makes things worse

Many people feel that controlling for more variables is always safer. That
feeling is wrong.

A **collider** is a variable caused by both $X$ and $Y$ — a common *effect*,
where a confounder is a common *cause*. Conditioning on a collider (holding it
fixed, or only looking at rows where it has a certain value) *creates* an
association that was not there before:

```mermaid {#fig:collider caption="A collider is a common effect. X and Y are independent, but conditioning on C — by controlling for it, or by selecting on it — induces a spurious association between them."}
graph LR
  X[X: talent] --> C[C: admitted to the programme]
  Y[Y: connections] --> C
  style C fill:#fecaca,stroke:#c94b4b
```

Here is an example. Suppose talent and connections are independent in the
population: knowing someone's talent tells you nothing about their connections.
Suppose either one is enough to get admitted to some programme. Now look only at
the admitted people. If someone there has no connections, they must be talented
— that is the only way they got in. So *within the admitted group* the two
traits are *negatively* correlated. The association is created entirely by
choosing to look only at the admitted group.

{{term:collider-bias}} is the reason "control for everything" is bad advice.
Whether you should adjust for a variable depends on its causal role — on where
it sits in the chain of causes:

{#tbl:adjustment-rules caption="Whether to adjust for a variable depends on its causal position, which is not determinable from the data."}

| Role of Z | Adjust? | Why |
|---|---|---|
| Confounder (Z → T, Z → Y) | **yes** | closes the back-door path |
| Collider (T → Z ← Y) | **no** | conditioning creates a spurious path |
| Mediator (T → Z → Y) | **no**, for the total effect | removes part of the effect you want |
| Descendant of the outcome | **no** | a form of leakage ({{ch:ds-leakage}}) |
| Predictor of Y only | optional | reduces variance, no bias effect |

A few terms from the table. A *mediator* is a step in the middle of the causal
chain: the treatment works *through* it. A *descendant of the outcome* is
something caused by the outcome. A *predictor of Y only* affects the outcome but
has nothing to do with who got treated.

The lesson to take to heart: **you cannot decide what to adjust for by looking
at the data.** Two variables can look identical statistically and still need
opposite treatment, because their causal roles differ. The decision needs a
causal model — a picture of what causes what. That model comes from knowing the
domain, not from the numbers.

## 6. Mathematical Foundation

### 6.1 Constructing Simpson's paradox

Take two treatments and two subgroups of patients. The numbers below are chosen
so that the reversal comes out exactly.

{#tbl:simpson-numbers caption="Recovery rates by treatment and severity. Treatment A wins in both subgroups and loses overall."}

| | Mild cases | Severe cases | Combined |
|---|---|---|---|
| **Treatment A** | 81/87 = **93%** | 192/263 = **73%** | 273/350 = **78%** |
| **Treatment B** | 234/270 = 87% | 55/80 = 69% | 289/350 = **83%** |

Treatment A has the higher recovery rate among mild cases (93% vs 87%). It
*also* has the higher rate among severe cases (73% vs 69%). Yet when you pool
everyone together, A has the lower rate (78% vs 83%). A wins every round and
still loses the match.

Nothing is miscalculated. The reversal comes from the *allocation* — who got
which treatment. A was given mostly to severe cases (263 of 350 patients). B was
given mostly to mild ones (270 of 350). Severity affects both things: which
treatment you received, and whether you recovered. So severity is a confounder.

Formally, the pooled rate for treatment $t$ is a weighted average of the
subgroup rates:

$$
\Prob(\text{recover} \mid t) = \sum_{s} \Prob(\text{recover} \mid t, s)\,
  \Prob(s \mid t)
$$ (eq:pooled-rate)

The weights $\Prob(s \mid t)$ — the share of each severity level among people
who got a given treatment — differ between the treatments. Treatment A's average is
dragged down because most of its weight sits on the harder cases. It is like
comparing two teachers by pass rate when one teaches the hardest class.

The adjustment formula {{eq:adjustment-formula}} instead weights by how severity
is spread across the *whole population*:

$$
\Prob(\text{recover} \mid do(t)) = \sum_{s} \Prob(\text{recover} \mid t, s)\,
  \Prob(s)
$$ (eq:adjusted-rate)

This gives A its advantage back. {{sec:7-implementation}} computes both
versions.

> IMPORTANT: The key point is this. {{eq:pooled-rate}} and {{eq:adjusted-rate}}
> are both correct arithmetic on the same table. Which one answers your question
> depends on what severity *is*. If it is a confounder, you adjust. If it is a
> consequence of the treatment, you do not. **That is not a fact about the
> data.** Suppose severity were measured *after* treatment and was changed by
> it. Then adjusting would be wrong, and the pooled figure would be right. The
> table would look exactly the same in both worlds.

### 6.2 The magnitude of confounding bias

Take a binary confounder $Z$ (one that is either present or absent). The bias
in the naive comparison is

$$
\text{bias} = \big(\E[Y \mid Z=1] - \E[Y \mid Z=0]\big)\,
  \big(\Prob(Z=1 \mid T=1) - \Prob(Z=1 \mid T=0)\big)
$$ (eq:confounding-bias)

It is a product of two terms:

- how much $Z$ affects the outcome, and
- how differently $Z$ is spread between the treatment groups.

Both must be nonzero for confounding to cause harm. Think of the cases. A
variable strongly linked to the outcome but evenly balanced across groups causes
no bias. That is exactly what randomisation guarantees on average. A variable
that is badly unbalanced but has nothing to do with the outcome also causes no
bias. Multiply anything by zero and you get zero.

This gives you a practical check. For each possible confounder, estimate both
terms. Their product tells you how far your estimate could move because of it.

### 6.3 Deriving collider bias

Let $X$ and $Y$ be independent binary variables. Each is 1 with probability 0.5
— a fair coin flip. Let $C = \max(X, Y)$. In words: you are admitted if either
one qualifies.

Without conditioning, $\Prob(X=1 \mid Y=1) = \Prob(X=1) = 0.5$. Knowing one
tells you nothing about the other. They are independent.

Now condition on $C = 1$ — look only at the admitted. The possible cases are
$(1,0), (0,1), (1,1)$. Before conditioning each had probability 0.25. After you
drop the excluded case and rescale so the total is 1, each has $1/3$. Then

$$
\Prob(X=1 \mid Y=1, C=1) = \frac{\Prob(1,1)}{\Prob(1,1) + \Prob(0,1)}
  = \frac{1/3}{2/3} = 0.5
$$

$$
\Prob(X=1 \mid Y=0, C=1) = \frac{\Prob(1,0)}{\Prob(1,0)} = 1.0
$$

Among the admitted, knowing $Y=0$ guarantees $X=1$. The variables are now
strongly dependent. That dependence was created entirely by conditioning on
their common effect.

This mechanism explains several well-known effects. You condition on a collider
when you select on a combined outcome, when you analyse only a filtered
subgroup, or when you "control for" a variable that sits downstream. The
selection bias from {{ch:ds-collection}} is a special case. There, the collider
is simply being in the sample at all.

## 7. Implementation

```python {tier=A name=simpsons-paradox}
"""Simpson's paradox, confounding bias, and collider bias — all constructed.
"""
import numpy as np
import pandas as pd

# --- section 6.1: the reversal, exactly ------------------------------------
print("=" * 72)
print("Simpson's paradox: A wins in both subgroups and loses overall")
print("=" * 72)

data = pd.DataFrame([
    ("A", "mild",   81,  87),
    ("A", "severe", 192, 263),
    ("B", "mild",   234, 270),
    ("B", "severe", 55,  80),
], columns=["treatment", "severity", "recovered", "total"])
data["rate"] = data["recovered"] / data["total"]

pivot = data.pivot(index="treatment", columns="severity",
                   values=["recovered", "total", "rate"])
print(f"{'':<11} {'mild':>18} {'severe':>18} {'combined':>18}")
for t in ("A", "B"):
    sub = data[data.treatment == t]
    combined = sub["recovered"].sum() / sub["total"].sum()
    cells = []
    for s in ("mild", "severe"):
        row = sub[sub.severity == s].iloc[0]
        cells.append(f"{int(row.recovered)}/{int(row.total)} = {row.rate:.0%}")
    tot = f"{sub['recovered'].sum()}/{sub['total'].sum()} = {combined:.0%}"
    print(f"treatment {t:<2} {cells[0]:>18} {cells[1]:>18} {tot:>18}")

a_mild = data.query("treatment=='A' and severity=='mild'").iloc[0]
b_mild = data.query("treatment=='B' and severity=='mild'").iloc[0]
a_sev = data.query("treatment=='A' and severity=='severe'").iloc[0]
b_sev = data.query("treatment=='B' and severity=='severe'").iloc[0]
a_all = data.query("treatment=='A'")["recovered"].sum() / 350
b_all = data.query("treatment=='B'")["recovered"].sum() / 350

print(f"\nA beats B on mild   : {a_mild.rate:.1%} vs {b_mild.rate:.1%}  "
      f"({a_mild.rate > b_mild.rate})")
print(f"A beats B on severe : {a_sev.rate:.1%} vs {b_sev.rate:.1%}  "
      f"({a_sev.rate > b_sev.rate})")
print(f"A beats B overall   : {a_all:.1%} vs {b_all:.1%}  "
      f"({a_all > b_all})   <- REVERSED")

# --- eq. 25.6: why. the allocation differs ----------------------------------
print(f"\nwhy: severity is distributed very differently across treatments")
for t in ("A", "B"):
    sub = data[data.treatment == t]
    frac_severe = sub[sub.severity == "severe"]["total"].iloc[0] / sub["total"].sum()
    print(f"  treatment {t}: {frac_severe:.0%} of its patients were severe")

# --- eq. 25.7: adjust by the POPULATION distribution ------------------------
pop = data.groupby("severity")["total"].sum()
pop_frac = pop / pop.sum()
print(f"\npopulation severity mix: "
      f"{ {k: f'{v:.0%}' for k, v in pop_frac.items()} }")

print(f"\n{'treatment':<11} {'pooled (eq. 25.6)':>20} "
      f"{'adjusted (eq. 25.7)':>22}")
for t in ("A", "B"):
    sub = data[data.treatment == t].set_index("severity")
    pooled = sub["recovered"].sum() / sub["total"].sum()
    adjusted = sum(sub.loc[s, "rate"] * pop_frac[s] for s in pop_frac.index)
    print(f"{t:<11} {pooled:>20.1%} {adjusted:>22.1%}")

print("\nAdjusting for severity recovers A's advantage. Both computations are")
print("arithmetically correct on the same table; which one answers your")
print("question depends on whether severity is a confounder or a consequence")
print("of treatment — and the table cannot tell you which.")

# --- eq. 25.8: the magnitude of confounding bias ----------------------------
print("\n" + "=" * 72)
print("confounding bias is a product of two terms (eq. 25.8)")
print("=" * 72)

rng = np.random.default_rng(0)
n = 400_000
print(f"{'Z effect on Y':>14} {'Z imbalance':>13} {'predicted bias':>16} "
      f"{'measured':>10}")
for z_effect in (0.0, 0.3):
    for imbalance in (0.0, 0.5):
        # Z is a confounder: it drives assignment and the outcome.
        z = rng.random(n) < 0.5
        p_treat = 0.5 + imbalance * (z - 0.5)
        t = rng.random(n) < p_treat
        true_effect = 0.10
        y = (0.3 + true_effect * t + z_effect * z
             + rng.normal(0, 0.05, n))

        naive = y[t].mean() - y[~t].mean()
        measured_bias = naive - true_effect
        p_z_given_t1 = z[t].mean()
        p_z_given_t0 = z[~t].mean()
        predicted = z_effect * (p_z_given_t1 - p_z_given_t0)
        print(f"{z_effect:>14.2f} {imbalance:>13.2f} {predicted:>16.4f} "
              f"{measured_bias:>10.4f}")

print("\nBias requires BOTH: Z must affect the outcome AND be distributed")
print("differently across treatment groups. Either term at zero, no bias —")
print("which is exactly what randomisation guarantees for the second term.")

# --- section 5.2: randomisation eliminates the selection term ---------------
print("\n" + "=" * 72)
print("randomisation zeroes the selection-bias term of eq. 25.3")
print("=" * 72)

n = 300_000
engagement = rng.normal(0, 1, n)              # an UNMEASURED confounder
y0 = 0.20 + 0.15 * engagement                 # baseline retention
y1 = y0 + 0.05                                # true effect: +5pp for everyone
true_ate = (y1 - y0).mean()

# Observational: engaged users self-select into the treatment.
t_obs = rng.random(n) < 1 / (1 + np.exp(-2 * engagement))
y_obs = np.where(t_obs, y1, y0)
naive_obs = y_obs[t_obs].mean() - y_obs[~t_obs].mean()
selection_term = y0[t_obs].mean() - y0[~t_obs].mean()

# Randomised: assignment is a coin flip, ignoring engagement entirely.
t_rct = rng.random(n) < 0.5
y_rct = np.where(t_rct, y1, y0)
naive_rct = y_rct[t_rct].mean() - y_rct[~t_rct].mean()
selection_rct = y0[t_rct].mean() - y0[~t_rct].mean()

print(f"true ATE                          : {true_ate:>+8.4f}")
print(f"\n{'design':<16} {'observed diff':>15} {'selection term':>16} "
      f"{'error':>9}")
print(f"{'observational':<16} {naive_obs:>+15.4f} {selection_term:>+16.4f} "
      f"{naive_obs - true_ate:>+9.4f}")
print(f"{'randomised':<16} {naive_rct:>+15.4f} {selection_rct:>+16.4f} "
      f"{naive_rct - true_ate:>+9.4f}")
print("\nThe observational estimate is roughly "
      f"{naive_obs/true_ate:.0f}x the true effect. Randomisation drives the")
print("selection term to zero WITHOUT measuring engagement — which is why it")
print("protects against confounders you do not know exist (eq. 25.5).")

# --- section 6.3: collider bias ---------------------------------------------
print("\n" + "=" * 72)
print("collider bias: conditioning CREATES an association")
print("=" * 72)

n = 200_000
talent = rng.normal(0, 1, n)
connections = rng.normal(0, 1, n)             # independent by construction
admitted = (talent + connections) > 1.2       # a common effect

print(f"correlation in the whole population : "
      f"{np.corrcoef(talent, connections)[0,1]:+.4f}")
print(f"correlation among the ADMITTED      : "
      f"{np.corrcoef(talent[admitted], connections[admitted])[0,1]:+.4f}")
print(f"correlation among the REJECTED      : "
      f"{np.corrcoef(talent[~admitted], connections[~admitted])[0,1]:+.4f}")
print(f"\n({admitted.mean():.0%} were admitted)")
print("\nTalent and connections are independent by construction. Restricting")
print("to the admitted manufactures a negative association: among those who")
print("got in, someone with few connections must have had talent.")
print("\nThis is the same mechanism as selection bias (Chapter 22) and is why")
print("'control for everything' is bad advice (table 25.1).")
```

## 8. Practical Example

The practical skill is deciding what to adjust for. The example below works
through a realistic case. In it, three answers all differ: the naive answer
(adjust for nothing), the over-adjusted answer (adjust for everything), and the
correct answer.

```python {tier=A name=adjustment-decisions}
"""Choosing adjustment variables from causal structure, not from the data.

Four candidate covariates with identical statistical prominence and four
different correct treatments.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(4)
n = 250_000

# --- the true causal structure ----------------------------------------------
# tenure    -> confounder: drives both feature adoption and retention
# adopted   -> the treatment
# engagement-> mediator:   adoption causes engagement causes retention
# support   -> collider:   both adoption and retention affect contacting support
# region    -> predictor of the outcome only

tenure = rng.normal(0, 1, n)
adopted = (rng.random(n) < 1 / (1 + np.exp(-(0.9 * tenure))))
TRUE_DIRECT = 0.04
engagement = 0.5 * adopted + 0.3 * tenure + rng.normal(0, 0.5, n)
region_effect = rng.normal(0, 0.3, n)
retention = (0.30
             + TRUE_DIRECT * adopted            # the direct effect
             + 0.06 * engagement                # the mediated path
             + 0.10 * tenure                    # confounding path
             + region_effect
             + rng.normal(0, 0.1, n))
support = 0.4 * adopted + 0.4 * retention + rng.normal(0, 0.4, n)  # collider

df = pd.DataFrame({"adopted": adopted.astype(int), "tenure": tenure,
                   "engagement": engagement, "support": support,
                   "region_effect": region_effect, "retention": retention})

# The total effect of adoption = direct + through engagement.
TRUE_TOTAL = TRUE_DIRECT + 0.06 * 0.5
print(f"true DIRECT effect of adoption : {TRUE_DIRECT:+.4f}")
print(f"true TOTAL effect (direct + via engagement) : {TRUE_TOTAL:+.4f}\n")


def estimate(adjust_for):
    """Regress retention on adoption, adjusting for the named covariates."""
    cols = ["adopted"] + list(adjust_for)
    X = np.column_stack([np.ones(n)] + [df[c].to_numpy() for c in cols])
    beta, *_ = np.linalg.lstsq(X, df["retention"].to_numpy(), rcond=None)
    return beta[1]


scenarios = [
    ("nothing (naive)",              [],                              TRUE_TOTAL),
    ("tenure (the confounder)",      ["tenure"],                      TRUE_TOTAL),
    ("tenure + engagement",          ["tenure", "engagement"],        TRUE_DIRECT),
    ("tenure + support (collider)",  ["tenure", "support"],           TRUE_TOTAL),
    ("tenure + region",              ["tenure", "region_effect"],     TRUE_TOTAL),
    ("everything",                   ["tenure", "engagement",
                                      "support", "region_effect"],    TRUE_DIRECT),
]

print(f"{'adjusting for':<30} {'estimate':>10} {'target':>9} {'error':>9}")
print("-" * 62)
for label, cols, target in scenarios:
    est = estimate(cols)
    print(f"{label:<30} {est:>+10.4f} {target:>+9.4f} {est - target:>+9.4f}")

print("\ninterpretation:")
print("  nothing            — biased upward: the tenure back-door path is open")
print("  tenure             — correct for the TOTAL effect; the back door is closed")
print("  tenure+engagement  — correct for the DIRECT effect; adjusting for a")
print("                       mediator removes the path you may have wanted")
print("  tenure+support     — the SIGN FLIPS. Support is a collider, and")
print("                       conditioning on it opens a spurious path strong")
print("                       enough to turn a real positive effect negative.")
print("                       An analyst who 'controlled for support contacts'")
print("                       would conclude the feature HARMS retention.")
print("  tenure+region      — unchanged estimate, smaller variance: adjusting")
print("                       for an outcome-only predictor is free precision")
print("  everything         — the 'control for everything' default, which here")
print("                       silently answers a different question AND is")
print("                       contaminated by the collider")

# --- the variance benefit of adjusting for an outcome predictor -------------
print("\n" + "=" * 72)
print("adjusting for an outcome-only predictor reduces variance")
print("=" * 72)
ests_without, ests_with = [], []
for _ in range(300):
    idx = rng.choice(n, 4000, replace=False)
    sub = df.iloc[idx]
    for cols, store in ((["tenure"], ests_without),
                        (["tenure", "region_effect"], ests_with)):
        X = np.column_stack([np.ones(len(sub))]
                            + [sub[c].to_numpy() for c in ["adopted"] + cols])
        b, *_ = np.linalg.lstsq(X, sub["retention"].to_numpy(), rcond=None)
        store.append(b[1])

print(f"{'adjustment':<26} {'mean estimate':>15} {'sd of estimate':>16}")
print(f"{'tenure only':<26} {np.mean(ests_without):>+15.4f} "
      f"{np.std(ests_without):>16.4f}")
print(f"{'tenure + region':<26} {np.mean(ests_with):>+15.4f} "
      f"{np.std(ests_with):>16.4f}")
print(f"\nSame estimate, {np.std(ests_without)/np.std(ests_with):.1f}x tighter. "
      f"Adjusting for a variable that predicts")
print("the outcome but not the treatment costs nothing and buys precision.")

print("\n" + "=" * 72)
print("the point")
print("=" * 72)
print("All four covariates look similar in the data: each correlates with")
print("both adoption and retention. Their correct treatment is opposite in")
print("three of the four cases, and nothing in the table distinguishes them.")
print("The decision comes from a causal model, which comes from knowing how")
print("the system works.")
```

## 9. Common Mistakes

**Reading a correlation as a causal effect.** Four explanations are always
possible. You have to rule out three of them.

**Controlling for everything available.** Colliders and mediators make
adjustment actively harmful. More is not safer.

**Adjusting for a mediator when you want the total effect.** A mediator is the
route the effect travels along. Adjusting for it blocks the very path you were
trying to measure.

**Adjusting for a post-treatment variable.** Such a variable comes after the
treatment and is affected by it. Conditioning on it is a form of leakage
({{ch:ds-leakage}}).

**Assuming a large sample rules out confounding.** Confounding bias does not
shrink as $n$ (the sample size) grows ({{eq:confounding-bias}}). A bigger
sample just gives you the wrong answer more precisely.

**Believing "we adjusted for confounders" settles it.** The assumption that you
measured them all cannot be tested.

**Choosing the pooled or subgroup answer by which is more convenient.** That
choice is a causal claim. Argue for it as one.

**Reading regression coefficients as causes by default.** A coefficient is a
conditional association — how two things move together once others are held
fixed. It is causal only under assumptions, and you should state them.

**Concluding causation from a large effect.** A big number is not evidence of a
mechanism. A strong confounder can produce a big number too.

**Restricting the analysis to a subgroup defined by an outcome.** This is
collider bias under another name.

## 10. Connection to Previous Chapters

{{ch:math-covariance}} showed that correlation measures linear association and
nothing more. This chapter goes further: even a perfect measure of association
would not prove causation. {{ch:math-probability}} gives you the conditional
probability that {{eq:adjustment-formula}} is written in. The collider
derivation in {{sec:6-mathematical-foundation}} is just Bayes' theorem applied
to a common effect. {{ch:ds-eda}} built the habit of splitting data into
subgroups. Simpson's paradox is what happens when you do that and the answer
flips. {{ch:ds-collection}} covered selection bias, which is collider bias where
the collider is membership of the sample.

Looking ahead: {{ch:ds-experiments}} shows how to run randomised experiments in
practice. It is the constructive answer to this chapter's warnings.
{{ch:ds-leakage}} covers post-treatment variables from the prediction side.

Beyond Part III: {{ch:ml-linear-regression}} returns to what regression
coefficients mean. {{ch:rai-interpretability}} separates what a model pays
attention to from what actually causes the outcome. That is the same
distinction at a different level. {{cite:simpson1951}} is the original paper.

## 11. Exercises

**Beginner**

1. State the fundamental problem of causal inference in one sentence.
2. Ice cream sales go up and down with drownings. Give all four explanations
   from {{sec:4-intuitive-explanation}}.
3. Define a confounder. Give an example from a field you know.
4. Why does randomisation work even for confounders you did not measure?
5. What is a collider? Why is conditioning on one harmful?

**Intermediate**

6. Check the arithmetic of {{tbl:simpson-numbers}}. Then compute the adjusted
   rates using {{eq:adjustment-formula}}.
7. Use {{eq:confounding-bias}} to compute the bias when $Z$ raises the outcome
   by 0.2 and is present in 70% of the treated and 30% of the untreated.
8. Explain why adjusting for a mediator answers a different question. Name both
   questions.
9. A study finds that among patients in hospital, smoking goes with *lower*
   COVID severity. Give an explanation based on a collider.
10. Your treated and control groups look identical on ten measured variables.
    Does that prove there is no confounding? Why not?
11. Explain why a large sample does not reduce confounding bias.

**Advanced**

12. Derive {{eq:causal-decomposition}} from {{eq:observed-difference}}.
13. Prove that randomisation makes the selection-bias term zero. Say where you
    use {{eq:ignorability}}.
14. Derive {{eq:confounding-bias}} for a binary confounder.
15. Extend the collider derivation of {{sec:6-mathematical-foundation}} to
    continuous variables. Explain why the correlation it creates is negative.
16. Build a dataset that shows Simpson's paradox where the *correct* answer is
    the pooled one. Explain what makes it correct there.

**Implementation**

17. Write a function that takes a treatment, an outcome and a possible
    confounder. It should report both terms of {{eq:confounding-bias}} and
    their product.
18. Simulate a mediator. Show from the data that adjusting for it gives you the
    direct effect, not the total effect.
19. Build a simulation where an unmeasured confounder flips the sign of the
    estimated effect. Show that randomisation recovers the truth.
20. Implement inverse-probability weighting for a binary treatment. (This
    method reweights each unit by one over its chance of getting the treatment
    it got.) Compare it with stratified adjustment on the same simulated data.

**Reasoning**

21. An analyst says: "We controlled for all available covariates, so the effect
    is causal." What is wrong with this reasoning?
22. When is an observational estimate good enough to act on? What would you
    need to see first?

## 12. Chapter Summary

A causal effect compares an outcome with what would have happened otherwise,
for the same unit. You only ever see one of the two. This is the fundamental
problem of causal inference. So every method estimates an average effect, even
though no individual effect is ever observed.

The difference you see between treated and untreated groups splits into two
parts. The first is the effect on the treated. The second is a selection term:
how the two groups would have differed anyway. Confounding is exactly this
second term being nonzero. Its size is the product of two things: how much the
confounder affects the outcome, and how unevenly it is spread across the
treatment groups. It does not shrink as the sample grows.

Randomisation makes treatment independent of the potential outcomes. That
pushes the selection term to zero. Its decisive advantage is that this holds
even for confounders you did not measure and do not know about. That is why an
experiment is a stronger *kind* of evidence than any observational analysis.

Simpson's paradox gives two correct calculations that point in opposite
directions. Which one is right depends on whether the subgroup variable is a
confounder or a result of the treatment. That is a causal question, and the
table cannot answer it. This is the clearest proof that data alone does not
settle a causal conclusion.

Adjusting for more variables is not safer. Adjust for confounders. Never adjust
for colliders, because conditioning on a common effect creates an association
that was not there. Do not adjust for mediators if you want the total effect.
Variables that only predict the outcome are optional: adjusting for them gives
you more precision at no cost. The right choice depends on causal role. Two
variables that look identical in the statistics can need opposite handling.
