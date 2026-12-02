---
id: aids-agentic-eda
number: 179
part: XX
tier: full
status: draft
requires: [check-strong-build-weak, gradeable-is-not-representative,
           meaning-lives-outside-the-schema, habituation]
provides: [exploration-is-a-search, more-exploration-finds-only-noise,
           holdout-beats-correction, cleaning-choices-move-the-answer,
           speed-makes-the-multiverse-free]
citations: [testini2025dsautomation, huang2024dacode, lu2024aiscientist,
            li2023bird, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why more exploration finds more false results but no more true ones.
- Say why, for exploratory work in particular, re-testing on held-out data beats a
  *multiple-comparisons correction* (a rule that makes the bar for "significant"
  stricter when you run many tests).
- Name the one input that every such correction needs — and that automation
  destroys.
- Put a number on how far a reasonable data-cleaning pipeline can move an estimate.
- Explain why the same speed that makes automated exploration dangerous also makes
  *multiverse reporting* free. (Multiverse reporting means showing the results of
  every reasonable way of doing the analysis, not just one.)

## 2. Why This Matters

{{ch:aids-stack}} found that the exploration stage has almost the weakest verifier in
the pipeline. Its checks catch $15\%$ of errors, against $80\%$ at the model stage.
And {{eq:check-strong-build-weak}} said the weak stages are where building a new
verifier pays off most. This chapter is about what happens if, instead, you automate
one of those weak stages.

The result is not that the agent explores badly. {{sec:9-practical-example}} finds
something more awkward: **more exploration finds no more real effects, and many more
fake ones.** On the same data, as the number of comparisons rises from ten to nine
hundred, true findings stay flat at about $4.3$. False findings rise from $0.18$ to
$44.6$. And *precision* — the share of reported findings that are real — falls from
$96.4\%$ to $8.9\%$ ({{eq:more-exploration-finds-only-noise}}).

Put in terms that matter: a human exploring for an afternoon reports $5.0$ findings,
of which $4.3$ are real. An agent exploring for an hour reports $49.1$, of which
$4.3$ are real. **Same discoveries, ten times the noise.** It is like fishing with a
bigger net in a pond with only a few fish: you do not catch more fish, you just pull
up more weeds.

The standard fixes work, and one of them suits this job much better. *Bonferroni
correction* divides the significance threshold by the number of tests. At four
hundred comparisons it reaches $95.9\%$ precision, but throws away $78\%$ of the real
findings. A held-out re-test keeps $85\%$ of them, at $81.1\%$ precision
({{eq:holdout-beats-correction}}). The point of exploring is to come up with
candidates. A method that throws most of them away defeats that point.

And there is a reason the holdout is not just better, but necessary. Every correction
needs to know how many comparisons were run. And **an agent that explores and reports
what it found does not tell you how much it looked at.** If you correct as though
twenty-five tests happened when really nine hundred did, you get $54.2\%$ precision
instead of $94.5\%$.

The second half of the chapter turns to cleaning. The finding there is that
"cleaning" is mostly not fixing errors but making choices. Across $288$ reasonable
pipelines, a true effect of
$0.30$ gave estimates anywhere from $-0.050$ to $0.570$. That spread is $6.1$ times
wider than the confidence interval that got reported
({{eq:cleaning-choices-move-the-answer}}).

## 3. Prerequisites

You need {{eq:check-strong-build-weak}} and the gradeability argument from
{{ch:aids-stack}}. This chapter looks at the two stages with the weakest verifiers.

You need {{eq:meaning-lives-outside-the-schema}} from {{ch:aids-text-to-sql}}. Its
conclusion — write the convention down somewhere a computer can run it — comes back
here in a different form.

You need {{eq:habituation}} from {{ch:ag-termination}}. It says people stop paying
attention to things they see over and over. That decides what human review of
exploration output can achieve.

You should already know hypothesis testing and the problem of multiple comparisons.

## 4. Intuitive Explanation

An analyst opens a dataset with a question in mind. They check the obvious things.
Does the effect show up by region? By *cohort* (a group that started at the same
time)? By month? Once they have answered those, they keep looking: cross-tabs,
correlations, splits into subgroups. This is *exploratory data analysis* (EDA). It is
a good and necessary activity.

It also has a property people have known about for a century: **with enough
comparisons on a limited amount of data, something always looks significant.** At a
$5\%$ threshold, one comparison in twenty comes up positive by pure chance. So twenty
comparisons give you one false hit. Nine hundred give you forty-five.

The key thing is what happens to the *true* findings over the same range. They do not
grow. The dataset has however many real effects it has. Once the analyst has tested
the ideas they came in with, every further comparison comes from a pool with nothing
real in it.

{{sec:9-practical-example}} makes this concrete. True findings stay flat at $4.3$
across the whole range. False findings rise from $0.18$ to $44.6$.

Now put an agent on the job. The agent is not worse at statistics than the analyst;
it may even be better. But it runs eight hundred comparisons in the time the analyst
runs twenty. And the number of false discoveries depends on that count. **Automating
exploration multiplies the noise and leaves the signal where it was.**

That is an uncomfortable conclusion, because exploration is one of the things agents
look most impressive at. The output is huge and believable — plots, cross-tabs, "I
noticed that customers in the northeast segment show a $12\%$ higher conversion
rate". And it is mostly meaningless.

There are two fixes, and they behave differently. A **correction** makes the
significance threshold stricter in proportion to the number of tests. A **holdout**
re-tests each candidate finding on data the exploration never saw.

For exploration in particular, the holdout wins, and by a lot. Bonferroni works by
making it very hard to declare anything at all. That is right when you are
confirming one idea, and wrong when you are generating candidates. It throws away
most of the real findings along with the false ones.

But the deciding argument is a different one. A correction needs to know the
*denominator* — how many tests were run. The agent reports three interesting
patterns. It does not report the eight hundred it threw away, and often it has not
even counted them. **The automation destroys exactly the input every correction
needs.** The holdout is the only method that does not need it.

Then comes cleaning, where the word itself hides a lot.

"Cleaning" sounds like fixing — removing errors, putting the data back to what it
should have been. Some of it is. But most of it is choosing between reasonable
options. Drop the rows with missing values, or *impute* them (fill them in with an
estimate)? Keep the outliers, or *winsorise* them (cap extreme values at a set
level)? Keep the first copy of a duplicate, or merge the copies? Use local time, or
UTC (a single world-standard time)?

Every option can be defended. Every one produces a different dataset and a different
answer. {{sec:9-practical-example}} runs all $288$ combinations of five such
decisions. A true effect of $0.30$ gives estimates from $-0.050$ to
$0.570$. **The low end even has the opposite sign, and nobody did anything wrong.**

Compare that with a single pipeline's confidence interval, which has a width of
$0.102$. The spread caused by analysis choices is six times wider than the sampling
uncertainty the report actually tells you about.

An agent makes these choices too. It makes them quickly, consistently and
*invisibly*. The output is a number plus a paragraph about what was done. That
paragraph reads like a description, not like a list of decisions.

## 5. Formal Explanation

**Exploration as search.** Say a dataset contains $r$ real effects and $\nu$ null
comparisons (comparisons where there is truly nothing). Each test has power $\beta$
(the chance of spotting a real effect) and threshold $\alpha$ (the chance of a false
alarm on a null). An analyst tests their ready-made ideas first. So after $n$
comparisons:

$$\mathbb{E}[\text{TP}] = \beta \min(n, r), \qquad \mathbb{E}[\text{FP}] = \alpha \max(n - r, 0)$$ (eq:exploration-is-a-search)

Here TP means true positives and FP means false positives. The first levels off at
$\beta r$. The second grows without limit. Precision is:

$$P(n) = \frac{\beta \min(n,r)}{\beta \min(n,r) + \alpha (n-r)^+} \;\xrightarrow[n \to \infty]{}\; 0$$ (eq:more-exploration-finds-only-noise)

**Exploration has a top half that levels off and a bottom half that keeps growing in
a straight line.** That is the same shape as the extra server in
{{ch:mcp-production}}, with the same result: past a certain point, more is worse.

**Corrections.** A Bonferroni threshold $\alpha/n$ gives
$\mathbb{E}[\text{FP}] = \alpha(n-r)^+/n \le \alpha$. So the false positives are now
capped. But this costs power, because $\beta$ falls as the threshold gets stricter.
Write $\beta(\alpha')$ for the power at threshold $\alpha'$:

$$\text{TP}_{\text{Bonf}} = \beta(\alpha/n)\, r \ll \beta(\alpha)\, r$$

In plain words: with Bonferroni, you find far fewer of the real effects.

**Holdout.** Re-test each of the $\text{TP} + \text{FP}$ candidates on fresh data.
Real effects pass again at a rate $\sigma \approx \beta$. Nulls pass again only at
rate $\alpha$:

$$\text{TP}_{\text{hold}} = \sigma\beta r, \qquad \text{FP}_{\text{hold}} = \alpha^2 (n-r)^+$$ (eq:holdout-beats-correction)

The false term is now $\alpha^2$ instead of $\alpha$. That is a squared cut: with a
5% threshold, only 1 fake in 400 survives both tests, not 1 in 20. The true term only
loses the factor $\sigma$. So the holdout cuts false findings by *multiplying* two
small chances together. The correction cuts them by *raising the bar*. Only the
second one costs power.

Crucially, $\text{FP}_{\text{hold}}$ has no $1/n$ term in it: **the holdout does not
need to know $n$.** Now suppose you apply a correction with the wrong count,
$\hat{n} \ne n$. You get:

$$\mathbb{E}[\text{FP}] = \frac{\alpha}{\hat n}(n - r)^+$$

For a fixed $\hat n$, this grows without limit as $n$ grows. That is exactly what goes
wrong when the true count is never reported.

**The multiverse.** Say an analysis needs $k$ decisions. Decision $j$ has a set of
options $O_j$, and each option has an effect $\delta_{j o}$ on the estimate. The set
of all reasonable estimates is:

$$\mathcal{M} = \Big\{\theta + \textstyle\sum_j \delta_{j o_j} \;\Big|\; o_j \in O_j\Big\}, \qquad |\mathcal{M}| = \prod_j |O_j|$$ (eq:cleaning-choices-move-the-answer)

Its spread is $\sum_j (\max_o \delta_{jo} - \min_o \delta_{jo})$. This **adds up
across decisions**, so it grows in a straight line with the number of choices.
Meanwhile sampling error falls as $1/\sqrt{N}$, where N is the number of data points.
So for any analysis with several decisions and enough data, the spread from analysis
choices is bigger than the statistical spread. And more data does not help.

**And the way out.** Working through every member of $\mathcal{M}$ costs
$\prod_j |O_j|$ runs of the pipeline. For a human that is far too much work. For an
agent it is just a loop:

$$\text{cost}_{\text{multiverse}} / \text{cost}_{\text{single}} = \prod_j |O_j| \quad\text{— large for a human, small in wall-clock for an agent}$$ (eq:speed-makes-the-multiverse-free)

**The speed that makes automated exploration dangerous also makes multiverse
reporting affordable.** It is the one place in this part where the agent's strength
lines up with what good method requires.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Precision has no floor.** From {{eq:more-exploration-finds-only-noise}},
$P(n) \to 0$. There is no amount of exploration where the reported findings become
mostly noise and then settle down. They keep getting worse. That makes it different
from most kinds of decline in this book, which level off.

**The holdout's cut is squared, and the correction's is not.** From
{{eq:holdout-beats-correction}}, compare $\alpha^2$ with $\alpha/n$. For
$\alpha = 0.05$ these are equal at $n = 20$. Beyond that, the correction is stronger
against false positives, but weaker on true ones. The holdout's advantage is that it
cuts false findings without touching power.

**Spread from analysis choices grows, while statistical spread shrinks.**
{{eq:cleaning-choices-move-the-answer}} adds up in $k$, the number of decisions, while
the standard error is
$O(1/\sqrt{N})$. So the ratio of analysis uncertainty to statistical uncertainty grows
with both the sample size and the number of analysis steps. **Big data makes the
multiverse problem relatively worse, not better.**

## 7. Internal Mechanics

### 7.1 The forking path, drawn

The diagram shows how an exploration branches out from the starting question.

```mermaid {#fig:forking-paths caption="Exploration after the pre-formed hypotheses are exhausted. Every additional branch is drawn from the null pool, so the true findings saturate and the false ones do not."}
flowchart TD
    Q[the question you came with] --> H1[hypothesis 1]
    Q --> H2[hypothesis 2]
    Q --> H3[hypothesis 3]
    H3 --> E["...and then exploration"]
    E --> N1[by region]
    E --> N2[by cohort]
    E --> N3[by month]
    E --> N4[by region x cohort]
    E --> N5[by month, excluding Q1]
    E --> N6["...795 more"]
```

The lopsided shape of the diagram is the finding. The top three branches hold
whatever real effects the analyst suspected. The bottom branches are drawn from a
pool with nothing real in it — and that is where most of the volume is.

### 7.2 What a holdout means for an agent

The idea is simple. Sticking to it is not.

Split the data before the agent sees it. Give the agent one part to explore freely.
The more comparisons the better, since exploration is about generating candidates.
Then take the findings it reports and test each one, once, on the part it never
touched.

Two features make this a particularly good fit for automation.

**It does not need the agent to be honest about how it worked.** The agent may have
run eight hundred comparisons, or eight. The holdout test is the same either way.
That matters, because {{sec:9-practical-example}} shows the correction failing badly
when the count is wrong — and the count is exactly what an agent's report leaves out.

**It turns the agent's speed into an advantage.** Under a correction, more exploration
is costly: each extra test makes the threshold stricter for every finding. Under a
holdout, more exploration is free. Extra candidates only cost their own confirmation
tests. So the agent should explore *more*, not less — as long as confirmation is
enforced.

The hard part is that the holdout must truly stay untouched. An agent with access to
the whole dataset on disk will read it. So this is an *access-control* problem (who is
allowed to read which files), not something you fix with an instruction in the
prompt. It is the same containment argument {{ch:ag-security}} made: do not ask the
agent not to look; set things up so that it cannot. Think of an exam: you do not hand
students the answer sheet and ask them not to peek. You keep it locked away.

### 7.3 Why "interesting" is not a verifier

An exploring agent usually has a rule for what to report: what is *interesting*, or
*surprising*, or *notable*.

That rule is really a filter for extreme values. And in a large set of comparisons,
extreme values are mostly noise. **Picking for surprise picks for fakes**, because the
most surprising result among nine hundred comparisons is nearly always the one that
got the luckiest random draw.

So the agent's own sense of what is worth reporting makes the precision in
{{eq:more-exploration-finds-only-noise}} worse, not better. An agent that reported a
random sample of its comparisons would mislead you less than one that reports its
best ones.

That is a strange property to design around, but it has a clear lesson. The agent's
ranking is useful for deciding *which findings to confirm first*. On its own, it is
useless as evidence.

### 7.4 Visualisation inherits the same problem

Plots are exploration with the multiple-comparisons problem hidden from view.

An agent that draws forty charts has run forty comparisons. The ones that look
interesting are the ones with the most extreme patterns in this sample. Turning the
numbers into pictures does not change the arithmetic. If anything, a picture makes
the pattern more convincing: a scatter plot with a visible trend feels like evidence
in a way a $p$-value does not.

The practical rule: **count the charts as tests.** If an agent drew forty plots and
shows you three, the denominator is forty, and those three were picked for being
extreme.

### 7.5 Cleaning decisions that should be specified rather than made

{{eq:cleaning-choices-move-the-answer}} says the spread adds up across decisions. And
{{sec:9-practical-example}} says just two decisions caused $61\%$ of it. That
imbalance is what makes the problem manageable.

The answer is not to run every combination on every analysis. It is to find, once for
each data source, the decisions that cause the spread — and then *specify* them. For
example: this dataset's outlier policy is to winsorise at the $99$th percentile. This
column's missing values are filled in using the group average. This system's
timestamps are stored in UTC and shown in local time.

That is the conclusion of {{ch:aids-text-to-sql}} in a new setting: **when the missing
information is convention, write the convention down somewhere a computer can run
it.** A written cleaning policy turns a silent choice made fresh in each analysis into
a stated one that people can review and track over time. And it makes the agent's job
easier, not harder, because a written policy is an instruction it can follow.

### 7.6 Reporting the multiverse without drowning the reader

Running every combination is the right calculation, but the wrong thing to show a
reader. Here are three useful ways to report it:

**The spread, in terms of the decision.** Do not show all $288$ estimates. Say
something like: *across reasonable pipelines the estimate ranges from $-0.05$ to
$0.57$, and $71\%$ of them pass the threshold that would change the decision.* That
is one sentence, and it is the sentence the reader needs.

**The two decisions that matter.** {{sec:9-practical-example}} breaks the spread down
by decision. That shows which choices cause it. So the report can discuss outlier
handling and skip time zones.

**A specification diff.** Where a written policy exists, report only where the
analysis differs from it, and what effect that had. Analyses that follow the policy
just report a number. Analyses that depart from it have to explain why.

### 7.7 What human review can and cannot do here

The habituation finding from {{ch:ag-termination}} hits hard here, because exploration
naturally produces a lot of output. A reviewer shown forty charts per analysis is not
really looking at the fortieth.

So human review is the wrong way to control exploration volume. The right controls
are structural: a holdout the agent cannot reach, a written cleaning policy, and a
reported count of comparisons. **The human's remaining job is the one nothing else
can do: deciding whether the question was worth asking, and whether the answer would
change anything.** Showing them forty findings instead of three makes that job
harder, not easier.

### 7.8 The defence of exploratory automation

This chapter has been hard on exploring agents. It would be unfair to finish the
mechanics without making the case for the other side. There is a real one, and the
listings do not capture it.

**The value of exploration is not measured in confirmed findings.** Its purpose is to
change what the analyst thinks to ask next. A pattern that fails confirmation may
still have done that job. It may have pointed attention at a subgroup, a time period,
or a data-quality problem worth looking into.
{{eq:more-exploration-finds-only-noise}} prices *reported* findings. That is the right
thing to price when the output goes to someone making a decision. It is the wrong
thing when the output goes back to an analyst who will keep working.

That difference shapes the practical rule. The collapse in precision matters at the
boundary, where exploration output leaves the analyst and becomes a claim. It does not
matter inside the working loop. **An agent exploring for an analyst, who will then
confirm whatever interests them, is doing something useful. The same agent writing a
summary of findings for a manager is not.**

**And the coverage argument points the other way from the precision argument.** A
human exploring for an afternoon tests twenty things, chosen by habit: the cuts they
always look at, the segments they already know. An agent testing nine hundred covers
corners a person would never reach — and that is exactly where an unexpected real
effect would hide. The listing gives the agent no credit for this. It treats the six
real effects as equally easy for anyone to find. A model where some effects can only
be found by searching everything would show the agent finding effects the human never
would.

Both things are true at once. Together they lead to one clear recommendation, not a
half-way compromise. **Explore everything, confirm strictly, and never let unconfirmed
output cross the boundary.** Exploring everything is what agents are for. Strict
confirmation is what makes it safe. And guarding the boundary is the part
organisations get wrong — because an impressive-looking findings document is exactly
the kind of thing that gets passed around.

## 8. Implementation

There are two listings. The first measures what the amount of exploration does to
precision. The second measures how far reasonable cleaning choices can move an
answer.

```python {tier=A name=exploration-is-a-search}
"""Exploration at machine speed, and what it does to what you find.

ch:aids-stack found the exploration stage to have almost no verifier: there is no
reference answer for "was this exploration adequate". This listing measures a
consequence that is worse than the absence of a check.

Exploration is a search over comparisons. Each comparison can turn up a real
effect or a spurious one, and the spurious rate is a property of the DATA rather
than of the analyst -- with enough comparisons on finite data, something always
looks significant. That is the multiple-comparisons problem, and it has been known
for a century.

What changes when an agent does the exploring is the count. A human runs twenty
comparisons in an afternoon; an agent runs eight hundred in a minute. The false
discovery rate is a function of that count (eq:exploration-is-a-search), so
automating exploration multiplies the false findings rather than the findings.
"""
import numpy as np

rng = np.random.default_rng(4591)

M = 3000                # datasets simulated
N_REAL = 6              # genuine effects present
N_NULL = 900            # comparisons available with no real effect
POWER = 0.72            # chance a real effect is detected when tested
ALPHA = 0.05


def effective_alpha(n_tests, correction, alpha, n_real):
    """The per-test threshold each method actually applies."""
    if correction == "bonferroni":
        return alpha / max(n_tests, 1)
    if correction == "fdr":
        # Benjamini-Hochberg sits between alpha and alpha/n, closer to alpha
        # when there are many true effects among the tests.
        return alpha * (1.0 + min(n_real, n_tests)) / max(n_tests, 1)
    return alpha


def explore(n_tests, m=M, n_real=N_REAL, n_null=N_NULL, power=POWER,
            alpha=ALPHA, correction=None, holdout=False, assume_tests=None):
    """Run `n_tests` comparisons. The analyst tests the hypotheses they came
    with FIRST and then explores, so the real effects are always among the
    tested set and every additional comparison is a null. That ordering is what
    makes exploration a forking path rather than a wider search.

    `assume_tests` corrects as if that many tests had been run, which is what
    happens when the count is not reported.
    """
    n_tests = min(n_tests, n_real + n_null)
    tested_real = min(n_tests, n_real)
    tested_null = n_tests - tested_real

    a = effective_alpha(assume_tests or n_tests, correction, alpha, n_real)
    # Tightening the threshold costs power.
    pw = power * min((a / alpha) ** 0.25, 1.0)

    tp = rng.binomial(tested_real, pw, m)
    fp = rng.binomial(tested_null, min(a, 1.0), m)

    if holdout:
        # Re-test every candidate on held-out data: real effects mostly
        # survive, spurious ones survive at the base rate.
        tp = rng.binomial(tp, 0.85)
        fp = rng.binomial(fp, alpha)

    reported = tp + fp
    prec = np.where(reported > 0, tp / np.maximum(reported, 1), np.nan)
    return (float(tp.mean()), float(fp.mean()),
            float(np.nanmean(prec)) if np.isfinite(prec).any() else 0.0)


print(f"A dataset with {N_REAL} genuine effects and {N_NULL} comparisons that")
print(f"have none. Each real effect is detected {POWER:.0%} of the time it is")
print(f"tested; each null comparison looks significant {ALPHA:.0%} of the time.")
print()
print(f"{'comparisons run':>17}{'true found':>12}{'false found':>13}"
      f"{'precision':>11}")
print("-" * 53)
tab = {}
for n in (10, 25, 100, 400, 900):
    r = explore(n)
    tab[n] = r
    print(f"{n:>17}{r[0]:>12.2f}{r[1]:>13.2f}{r[2]:>11.1%}")

print()
print()
print("The same, framed as the analyst experiences it: how many of the things")
print("you would report are real.")
print()
print(f"{'who':>28}{'comparisons':>13}{'reported':>11}{'real ones':>12}")
print("-" * 64)
WHO = [("human, an afternoon", 20), ("human, a week", 60),
       ("agent, a minute", 400), ("agent, an hour", 900)]
wh = {}
for label, n in WHO:
    r = explore(n)
    wh[label] = (n, r[0] + r[1], r[0])
    print(f"{label:>28}{n:>13}{r[0] + r[1]:>11.2f}{r[0]:>12.2f}")

print()
print()
print("Corrections. Bonferroni divides the threshold by the number of tests;")
print("FDR control is less severe; a held-out re-test is neither.")
print()
print(f"{'method':>22}" + "".join(f"{'n=' + str(n):>12}" for n in (25, 400, 900)))
print("-" * 58)
cm = {}
for label, kw in (("none", {}), ("Bonferroni", {"correction": "bonferroni"}),
                  ("FDR control", {"correction": "fdr"}),
                  ("held-out re-test", {"holdout": True})):
    row = tuple(explore(n, **kw)[2] for n in (25, 400, 900))
    cm[label] = row
    print(f"{label:>22}" + "".join(f"{v:>12.1%}" for v in row))

print()
print()
print("What each method costs in real findings missed, at 400 comparisons.")
print()
print(f"{'method':>22}{'true found':>12}{'false found':>13}{'precision':>11}")
print("-" * 58)
ct = {}
for label, kw in (("none", {}), ("Bonferroni", {"correction": "bonferroni"}),
                  ("FDR control", {"correction": "fdr"}),
                  ("held-out re-test", {"holdout": True})):
    r = explore(400, **kw)
    ct[label] = r
    print(f"{label:>22}{r[0]:>12.2f}{r[1]:>13.2f}{r[2]:>11.1%}")

print()
print()
print("And the interaction that matters: a correction assumes you know how many")
print("comparisons were run. An agent that explores and reports only what it")
print("found does not tell you.")
print()
print(f"{'actual comparisons':>20}{'corrected as if 25':>20}"
      f"{'corrected correctly':>21}")
print("-" * 61)
un = {}
for n in (25, 100, 400, 900):
    wrong = explore(n, correction="bonferroni", assume_tests=25)[2]
    right = explore(n, correction="bonferroni")[2]
    un[n] = (wrong, right)
    print(f"{n:>20}{wrong:>20.1%}{right:>21.1%}")

print(f"""
The first table's second column is the one to read first, because it does not
move. {N_REAL} real effects exist and about {tab[10][0]:.1f} of them are found by
{10} comparisons. Running {900} instead finds {tab[900][0]:.1f} -- the same ones.

The false column goes from {tab[10][1]:.2f} to {tab[900][1]:.2f}, and precision
from {tab[10][2]:.1%} to {tab[900][2]:.1%}.

**More exploration does not find more real effects. It finds more spurious ones**
(eq:exploration-is-a-search), because after the hypotheses you came with are
exhausted, every additional comparison is drawn from the null pool.

The second table is that result in the units that matter. A human exploring for an
afternoon reports {wh['human, an afternoon'][1]:.1f} findings of which
{wh['human, an afternoon'][2]:.1f} are real. An agent exploring for an hour reports
{wh['agent, an hour'][1]:.1f} of which {wh['agent, an hour'][2]:.1f} are real.

**Same discoveries, {wh['agent, an hour'][1] / wh['human, an afternoon'][1]:.0f}
times the noise.** That is what automating an activity with no verifier buys, and
it is worth stating in exactly those terms: the agent did not explore worse than
the human. It explored more, and more is the problem.

The correction table shows the standard remedies working. At {400} comparisons,
uncorrected precision is {cm['none'][1]:.1%}; Bonferroni gives {cm['Bonferroni'][1]:.1%}.

But the cost table is where the choice is made. Bonferroni at {400} comparisons
keeps {ct['Bonferroni'][0]:.2f} real findings out of the {ct['none'][0]:.2f}
available -- it discards
{1 - ct['Bonferroni'][0] / ct['none'][0]:.0%} of the genuine discoveries to buy its
precision.

A held-out re-test keeps {ct['held-out re-test'][0]:.2f} at
{ct['held-out re-test'][2]:.1%} precision.

**For exploration specifically, the holdout dominates the correction.** The purpose
of exploring is to generate candidate hypotheses, and a method that discards
{1 - ct['Bonferroni'][0] / ct['none'][0]:.0%} of them has defeated the purpose in
order to protect against reporting them. Re-testing on data the exploration never
saw keeps {ct['held-out re-test'][0] / ct['none'][0]:.0%} of the candidates and
still reaches {ct['held-out re-test'][2]:.1%}.

The last table is why this is not merely a statistics reminder, and it is the
chapter's actual argument.

A correction requires knowing how many comparisons were run. Correcting as though
{25} tests happened when {900} did gives {un[900][0]:.1%} precision against
{un[900][1]:.1%} for correcting correctly.

**An agent that explores and reports what it found does not tell you how much it
looked at.** It reports three interesting patterns; it does not report the eight
hundred it discarded, and often it has not counted. So the input that every
correction needs is precisely the quantity the automation destroys.

Which gives the rule for this chapter. **An exploratory agent must hold out data,
because it cannot be trusted to report its own denominator** -- and the holdout is
the only method here that does not require one.""")
```

The second listing asks what cleaning decisions do to the result.

```python {tier=A name=cleaning-choices-move-the-answer}
"""Cleaning decisions are choices, and choices move the answer.

"Cleaning" sounds like correction -- removing errors, restoring the data to what
it should have been. Most cleaning decisions are not that. They are choices among
defensible options:

  missing values      drop the rows, impute the mean, impute by group, flag
  outliers            keep, winsorise, trim at 1%, trim at 5%
  duplicates          keep first, keep last, merge
  a category with 12  keep, fold into 'other', drop
  timezone at a boundary  the event's local time, or UTC

Each is defensible. Each produces a different dataset, and a different answer to
the same question. The spread across defensible pipelines is a real quantity, and
in many analyses it is larger than the effect being estimated
(eq:cleaning-choices-move-the-answer).

A human making these choices at least knows they chose. An agent produces one
number and a paragraph explaining what it did.
"""
import numpy as np
import itertools

rng = np.random.default_rng(4637)

M = 4000                # datasets
TRUE_EFFECT = 0.30      # the quantity being estimated, in whatever units

# (decision, options, how much each option shifts the estimate)
DECISIONS = [
    ("missing values",  ["drop rows", "impute mean", "impute by group", "flag"],
     [-0.09, +0.06, +0.01, -0.02]),
    ("outliers",        ["keep", "winsorise", "trim 1%", "trim 5%"],
     [+0.11, +0.02, -0.03, -0.12]),
    ("duplicates",      ["keep first", "keep last", "merge"],
     [-0.04, +0.05, +0.00]),
    ("rare categories", ["keep", "fold to other", "drop"],
     [+0.02, -0.01, -0.07]),
    ("timezone",        ["local", "UTC"],
     [+0.03, -0.03]),
]

NOISE = 0.05            # sampling noise on any single estimate


def estimate(choice_idx, m=M, true=TRUE_EFFECT, noise=NOISE):
    """The estimate produced by one specific pipeline."""
    shift = sum(DECISIONS[d][2][c] for d, c in enumerate(choice_idx))
    return true + shift + rng.normal(0, noise, m)


ALL = list(itertools.product(*[range(len(d[1])) for d in DECISIONS]))

print(f"An analysis with {len(DECISIONS)} cleaning decisions and")
print(f"{len(ALL)} defensible combinations. The true effect is {TRUE_EFFECT:.2f};")
print(f"sampling noise on any single estimate is {NOISE:.2f}.")
print()
print(f"{'decision':>18}{'options':>10}{'range of shift':>17}")
print("-" * 46)
for name, opts, shifts in DECISIONS:
    print(f"{name:>18}{len(opts):>10}{max(shifts) - min(shifts):>17.2f}")

print()
print()
print("Every defensible pipeline, run. The spread is the multiverse.")
print()
means = np.array([estimate(c).mean() for c in ALL])
print(f"{'true effect':>26}{TRUE_EFFECT:>10.3f}")
print(f"{'sampling noise (1 sd)':>26}{NOISE:>10.3f}")
print(f"{'lowest defensible estimate':>26}{means.min():>10.3f}")
print(f"{'highest defensible estimate':>26}{means.max():>10.3f}")
print(f"{'spread across pipelines':>26}{means.max() - means.min():>10.3f}")
print()
print(f"   The spread is {(means.max() - means.min()) / NOISE:.1f}x the sampling")
print(f"   noise and {(means.max() - means.min()) / TRUE_EFFECT:.0%} of the effect"
      f" being measured.")

print()
print()
print("What a single reported number could have been. Percentiles across the")
print("defensible pipelines:")
print()
for q in (0, 10, 25, 50, 75, 90, 100):
    print(f"{f'p{q}':>10}{np.percentile(means, q):>12.3f}")

print()
print()
print("Which decisions carry the spread. Range of the estimate as each single")
print("decision varies, with the others held at their first option:")
print()
print(f"{'decision':>18}{'range':>10}{'share of total':>16}")
print("-" * 44)
tot_var = 0.0
per = {}
for d, (name, opts, shifts) in enumerate(DECISIONS):
    base = [0] * len(DECISIONS)
    vals = []
    for c in range(len(opts)):
        base[d] = c
        vals.append(estimate(tuple(base)).mean())
    per[name] = max(vals) - min(vals)
    tot_var += per[name]
for name in per:
    print(f"{name:>18}{per[name]:>10.3f}{per[name] / tot_var:>16.1%}")

print()
print()
print("The sign question, which is what a decision actually turns on. Share of")
print("defensible pipelines that would support each conclusion, for three")
print("possible decision thresholds:")
print()
print(f"{'threshold':>12}{'above':>10}{'below':>10}{'verdict':>22}")
print("-" * 54)
th = {}
for t in (0.20, 0.30, 0.40):
    above = float((means > t).mean())
    th[t] = above
    verdict = ("unanimous" if above > 0.99 or above < 0.01
               else "contested" if 0.2 < above < 0.8 else "leaning")
    print(f"{t:>12.2f}{above:>10.1%}{1 - above:>10.1%}{verdict:>22}")

print()
print()
print("And what reporting the multiverse costs, against reporting one number.")
print()
one = estimate(ALL[0])
print(f"{'reporting style':>26}{'what the reader gets':>34}")
print("-" * 62)
print(f"{'a single pipeline':>26}{f'{one.mean():.3f} +/- {one.std():.3f}':>34}")
print(f"{'the multiverse':>26}"
      f"{f'{means.min():.3f} to {means.max():.3f} across {len(ALL)}':>34}")
print()
print(f"   The single-pipeline interval has width {2 * one.std():.3f}.")
print(f"   The multiverse spread is {means.max() - means.min():.3f}, "
      f"{(means.max() - means.min()) / (2 * one.std()):.1f}x wider.")

print(f"""
The spread is the whole listing. A true effect of {TRUE_EFFECT:.2f} produces
defensible estimates from {means.min():.3f} to {means.max():.3f}.

The low end has **the opposite sign from the truth**, and every pipeline that
produced it is defensible -- drop the missing rows, trim at {5}%, keep the first
duplicate. Nobody did anything wrong.

Against sampling noise of {NOISE:.2f}, the spread is
{(means.max() - means.min()) / NOISE:.1f} times larger
(eq:cleaning-choices-move-the-answer). Against the effect being measured it is
{(means.max() - means.min()) / TRUE_EFFECT:.0%}.

The last comparison is the one to take to an argument. A single pipeline reports
{one.mean():.3f} with an interval of width {2 * one.std():.3f}. The multiverse
spans {means.max() - means.min():.3f}, which is
{(means.max() - means.min()) / (2 * one.std()):.1f} times wider.

**The reported uncertainty describes sampling and omits the analysis**, and the
omitted part is the larger one. That is not a criticism of confidence intervals;
they measure what they claim to measure. It is a statement about what a single
number from a single pipeline can mean.

The decision table makes it concrete. At a threshold of {0.20:.2f},
{th[0.20]:.1%} of defensible pipelines support acting and {1 - th[0.20]:.1%}
support not acting. The analysis does not settle the question; the cleaning
choices do.

The per-decision table says where to look. Outlier handling carries
{per['outliers'] / tot_var:.1%} of the spread and timezone handling
{per['timezone'] / tot_var:.1%}, so the two are not equally worth discussing --
which is useful, because reporting a full multiverse is impractical and reporting
the two decisions that carry {(per['outliers'] + per['missing values']) / tot_var:.0%}
of it is not.

Now the part that concerns automation specifically.

Every one of these choices has to be made, and an agent makes them. It makes them
quickly, it makes them consistently, and it makes them **invisibly** -- the output
is a number and a paragraph saying what was done, which reads as a description of
the data rather than as a decision about it.

A human analyst is not better at choosing. They are, however, aware of having
chosen, and that awareness is what produces the sentence "we also tried it
winsorised and it did not change much" -- or, more importantly, its absence when it
did.

**The risk of automating cleaning is not that the agent chooses badly. It is that
the choice stops being visible as a choice**, and the multiverse collapses to a
point estimate whose uncertainty is understated
{(means.max() - means.min()) / (2 * one.std()):.0f}-fold.

Which suggests the intervention, and it is one automation is unusually good at. A
human cannot run {len(ALL)} pipelines. An agent can run them in the time it takes
to run one, and report the spread instead of the point.

**The same speed that makes exploratory automation dangerous makes multiverse
reporting free.** It is the one place in this part where the agent's advantage
lines up with the methodological need.""")
```

## 9. Practical Example

The first listing explores a dataset that has six real effects and nine hundred null
comparisons:

```
  comparisons run  true found  false found  precision
-----------------------------------------------------
               10        4.33         0.18      96.4%
              100        4.34         4.65      50.4%
              400        4.32        19.68      18.4%
              900        4.32        44.61       8.9%
```

**The true column does not move.** There are six real effects. Ten comparisons find
about $4.3$ of them. Nine hundred comparisons find the same ones — plus $44.6$ fake
ones ({{eq:more-exploration-finds-only-noise}}).

Put in terms that matter:

```
                         who  comparisons   reported   real ones
----------------------------------------------------------------
         human, an afternoon           20       5.02       4.32
             agent, a minute          400      24.07       4.34
              agent, an hour          900      49.09       4.31
```

Same discoveries, ten times the noise. **The agent did not explore worse. It explored
more, and more is the problem.**

Now the fixes:

```
                method  true found  false found  precision
----------------------------------------------------------
                  none        4.34        19.73      18.5%
            Bonferroni        0.97         0.05      95.9%
           FDR control        1.56         0.34      83.4%
      held-out re-test        3.70         0.98      81.1%
```

Bonferroni reaches $95.9\%$ precision by throwing away $78\%$ of the real findings. A
held-out re-test keeps $85\%$ of them at $81.1\%$
({{eq:holdout-beats-correction}}). **For exploration, whose purpose is to generate
candidates, the holdout wins outright.**

And here is the argument that settles it:

```
  actual comparisons  corrected as if 25  corrected correctly
-------------------------------------------------------------
                 100               93.2%                97.2%
                 400               73.1%                95.7%
                 900               54.2%                94.5%
```

**Every correction needs a denominator, and automation destroys it.** The agent
reports three findings. It does not report the eight hundred it threw away. The
holdout is the only method here that does not need that count.

The second listing runs all $288$ reasonable cleaning pipelines:

```
               true effect     0.300
     sampling noise (1 sd)     0.050
lowest defensible estimate    -0.050
highest defensible estimate    0.570
   spread across pipelines     0.620
```

**The lowest reasonable estimate has the opposite sign from the truth**, and every
pipeline that produces it can be defended. The spread is $12.4$ times the sampling
noise, and $207\%$ of the size of the effect being measured. In plain words: the
choices alone can swing the answer by twice the size of the thing you are trying to
measure.

Where the spread comes from:

```
          decision     range  share of total
--------------------------------------------
    missing values     0.149           24.0%
          outliers     0.231           37.1%
          timezone     0.061            9.7%
```

What it does to a decision:

```
   threshold     above     below               verdict
------------------------------------------------------
        0.20     71.2%     28.8%             contested
        0.30     39.2%     60.8%             contested
```

And how it compares with what gets reported:

```
           reporting style              what the reader gets
--------------------------------------------------------------
         a single pipeline                   0.331 +/- 0.051
            the multiverse        -0.050 to 0.570 across 288
```

**The reported uncertainty covers sampling but leaves out the analysis choices** — and
the part left out is $6.1$ times bigger.

The way out is that the agent's speed cuts the other way here. A human cannot run
$288$ pipelines. An agent can run them all in the time it takes to run one. **The same
speed that makes automated exploration dangerous makes multiverse reporting free**
({{eq:speed-makes-the-multiverse-free}}).

## 10. Production Considerations

Split the data before the agent sees it. Enforce the split with access control, not
with an instruction.

Let the agent explore freely on its half. Under a holdout, more exploration costs
nothing extra. Under a correction, it is costly.

Confirm every reported finding on the untouched half, once.

Count the charts as tests. Forty plots means a denominator of forty, and the three
you are shown were picked for being extreme.

Treat the agent's sense of "interesting" as a way to order confirmation tests, never
as evidence. Picking for surprise picks for noise.

For each data source, specify the cleaning decisions that cause the spread, once. In
the listing, two decisions caused $61\%$ of it.

Report the spread across reasonable pipelines instead of a single number — at least
for the decisions that cause it.

And do not use human review to control the volume of exploration.
{{eq:habituation}} says it fails exactly where the volume is.

## 11. Common Mistakes

**Treating more exploration as more discovery.** True findings level off.

**Using Bonferroni on exploratory work.** It throws away most of the candidates the
exploration was meant to produce.

**Correcting with a count nobody reported.** You get $54.2\%$ precision instead of
$94.5\%$.

**Protecting the holdout with a prompt instruction.** An agent with file access will
read it.

**Reading "interesting" as evidence.** It is a filter for extreme results.

**Not counting charts.** Pictures hide the number of comparisons and make the pattern
more convincing.

**Reporting one pipeline's interval as the whole uncertainty.** It leaves out the
larger part.

**Letting the agent choose the cleaning policy silently.** The choice stops being
visible as a choice.

## 12. Failure Modes

*Believable fake finding.* The typical output: a pattern that is really there in this
sample, gone in the next one, and reported with a chart.

*Precision collapse as volume grows.* Quality falls as the agent gets faster, and
nothing in the output shows it.

*Silent choice of pipeline.* One reasonable cleaning path is picked and described as
if it were simply what was done. The multiverse stays invisible.

*Uncertainty understated.* An interval six times too narrow — and calculated
correctly.

*Contaminated holdout.* The confirmation data was read during exploration. That
silently removes the only control that works.

*Reviewer overload.* Forty findings per analysis, and a reviewer who reads the first
three.

## 13. Alternatives

**Pre-registration.** Write down your hypotheses before looking at the data. Then the
denominator is known from the start. This is correct, but it gives up on what
exploration is for.

**Splitting the sample into three.** One part to explore, one to confirm, and one
kept for a final estimate. This gives you an unbiased size for the effect, not just a
confirmed yes-or-no on whether it exists.

**A written analysis policy.** The recommendation from {{sec:7-internal-mechanics}}:
convention written down once, in a form a computer can run, with versions tracked.

**Reporting a random sample of comparisons.** Odd, but it teaches you something. It
misleads less than reporting the best ones, and it is a useful sanity check.

**Not automating exploration.** A fair choice where no holdout is available and the
findings will be acted on.

## 14. Evaluation

Record the comparison count. An exploring agent should report how many comparisons it
ran. Most do not, simply because nobody asked.

Measure your confirmation rate: of the findings the agent reported, what share pass a
holdout test? It directly measures {{eq:more-exploration-finds-only-noise}}, and it is
cheap.

Run the multiverse on a finished analysis, and compare its spread with the interval
you reported. Doing this once, on something that mattered, usually convinces people.

Break the spread down by decision, so you know which two to specify.

And keep track of findings that were reported and later failed to repeat, grouped by
how much exploration produced them. That relationship is this chapter's claim, and you
can test it on your own past work.

## 15. Advanced Concepts

**Automated multiverse reporting.** {{eq:speed-makes-the-multiverse-free}} makes this
practical, and almost nothing does it. The engineering is straightforward: list the
decisions, run the grid, summarise the spread. {{maturity:EMERGING}}.

**Finding which decisions matter.** Automatically working out which analysis choices
a conclusion is sensitive to, so the report can name them.

**Adaptive data analysis.** A body of theory about reusing a holdout many times
without spoiling it. That is exactly the situation an agent creates, and the theory is
rarely used in practice. {{maturity:RESEARCH FRONTIER}}.

**Verifiers for whether exploration was enough.** This is the open problem from
{{ch:aids-stack}}. The question is not whether a finding is real, but whether the
exploration covered what it should have. Nothing tackles it yet.

## 16. Connection to Previous Chapters

The check-strong-build-weak rule from {{ch:aids-stack}} marked exploration as a stage
with a weak verifier. This chapter finds that automating it makes the weakness worse,
rather than exposing it.

The conclusion of {{ch:aids-text-to-sql}} — write the convention down in a form a
computer can run — comes back as the written cleaning policy, for the same reason.

The habituation finding from {{ch:ag-termination}} rules out human review as the
control. That forces the structural answers.

The containment argument from {{ch:ag-security}} returns as the reason the holdout
must be enforced by access control, not by instruction.

The shape from {{ch:mcp-production}} — a benefit that levels off against a cost that
keeps growing — appears again as {{eq:more-exploration-finds-only-noise}}.

Coming next: {{ch:aids-automl}} looks at the model stage. There the verifier is
strong, but one kind of error — leakage — makes the score look better the more wrong
the analysis is.

## 17. Exercises

1. Work out the value of $n$ at which Bonferroni cuts false positives more than the
   holdout does. Check your answer against the listing.

2. Build a three-way split — explore, confirm, estimate. Measure the bias in the
   effect size that a two-way split leaves behind.

3. Model an agent whose "interesting" filter picks the top tenth of results by effect
   size. Measure how much precision it loses compared with random reporting.

4. Add a term for linked decisions to the multiverse, since some cleaning choices
   depend on each other. Does the spread still simply add up?

5. Compute the multiverse for an analysis you have run. Compare its spread with the
   interval you reported.

6. Model reusing a holdout over many rounds. Find how many rounds it lasts before it
   stops being trustworthy.

## 18. Interview Questions

1. Your agent explored for an hour and found forty patterns. What do you conclude?

2. Why does more exploration not find more real effects?

3. Would you use Bonferroni correction on the output of exploration?

4. What input does every multiple-comparisons correction need? Why does automation not
   provide it?

5. Your analysis reports an effect of $0.33 \pm 0.05$. What is missing?

6. Is "this finding is surprising" evidence for it or against it?

## 19. Research Questions

1. Can "enough exploration" — coverage, not correctness — be defined in a way you can
   check?

2. How much reuse of a holdout does adaptive data analysis really allow, in a setting
   with agents?

3. Can we work out automatically which decisions a result is sensitive to, well
   enough to name the two choices that matter?

4. In real company data, does the rate at which reported findings repeat go down as
   exploration volume goes up?

5. What would a written analysis policy look like as a proper, runnable artefact in
   its own right?

## 20. Chapter Summary

Exploration is a search, and its arithmetic is harsh on speed. On the same data, as
comparisons rose from ten to nine hundred, true findings stayed flat at $4.3$. False
findings rose from $0.18$ to $44.6$, and precision fell from $96.4\%$ to
$8.9\%$ ({{eq:more-exploration-finds-only-noise}}). **More exploration finds no more
real effects and many more fake ones.** Once the ready-made ideas have been tested,
every further comparison comes from a pool with nothing real in it.

A human exploring for an afternoon reported $5.0$ findings, of which $4.3$ were real.
An agent exploring for an hour reported $49.1$, of which $4.3$ were real. The agent
did not explore worse. It explored more.

As for fixes, a held-out re-test beats a correction in this setting. Bonferroni
reached $95.9\%$ precision while throwing away $78\%$ of the real findings. The
holdout kept $85\%$ of them at $81.1\%$ ({{eq:holdout-beats-correction}}). The deciding
argument is that **every correction needs a comparison count, and automation destroys
it.** Correcting as though twenty-five tests ran when nine hundred did gives $54.2\%$
instead of $94.5\%$. The holdout is the only method that does not need the count.

On cleaning, the word hides the fact that most decisions are choices, not fixes.
Across $288$ reasonable pipelines, a true effect of $0.30$ gave estimates from
$-0.050$ to $0.570$ ({{eq:cleaning-choices-move-the-answer}}). The low end had the
opposite sign, and every path could be defended. The spread was $6.1$ times wider than
the reported confidence interval. The spread from analysis choices adds up with the
number of decisions, while sampling error falls as $1/\sqrt{N}$. So **more data makes
this relatively worse.**

The risk of automating cleaning is not that the agent makes bad choices. It is that
the choice stops being visible as a choice.

And the way out is the chapter's one piece of good news. Running $288$ pipelines is
far too much work for a human, and just a loop for an agent. **The same speed that
makes automated exploration dangerous makes multiverse reporting free**
({{eq:speed-makes-the-multiverse-free}}).

## 21. Further Reading

Read {{cite:testini2025dsautomation}} for the survey finding that exploratory
activities are the least evaluated. This chapter suggests that is not just an
oversight: these are the activities where the obvious score moves the wrong way.

Read {{cite:huang2024dacode}} for how agents perform on tasks that include exploration
stages. Read {{cite:lu2024aiscientist}} for a system that explores and reports at
scale — and read its results with this chapter's denominator question in mind.

Read {{ch:aids-stack}} for the verifier-strength argument that placed exploration
among the weak stages. Read {{ch:ag-security}} for why the holdout has to be enforced
by the structure of the system.

Read about the silent-failure category in {{cite:cemri2025mast}}. A fake exploratory
finding is that kind of failure, showing up in an analysis pipeline.
