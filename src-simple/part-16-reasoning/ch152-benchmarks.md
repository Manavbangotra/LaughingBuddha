---
id: rsn-benchmarks
number: 152
part: XVI
tier: full
status: draft
requires: [paraphrase-consistency, specification-is-the-ceiling,
           lucky-chain-rate]
provides: [score-is-a-draw, form-variance-share, ranking-stability,
           contamination-signature, reworded-benchmark, reliability-gap-measure]
citations: [mirzadeh2024gsmsymbolic, sprague2024tocot, cobbe2021gsm8k,
            lightman2023verify, brown2024monkeys, deepseek2025r1,
            wei2022cot, snell2024testtime]
---
## 1. Learning Objectives

By the end of this chapter you will be able to:

- Read a *benchmark* score as an estimate with a spread, not as an exact measurement. A
  benchmark is a fixed test set that people use to compare models. Its score looks like one
  precise number, but it is really one result out of many you could have got.
- Work out how much of that spread comes from the *wording* of the test, and how much comes
  from *sampling* (the ordinary randomness in the model's answers). You will also explain why
  running more trials on each question does not shrink the part caused by wording.
- Say how many *surface renderings* you need before a comparison between two models gives a
  ranking you can trust. A surface rendering is one particular wording of the same set of
  problems: same maths, different names, numbers and phrasing.
- Measure the effect of *contamination* without seeing anyone's training data. Contamination
  means the test questions leaked into the data the model was trained on, so the model may
  have seen the answers before.
- Explain why the measurement that detects contamination cannot tell it apart from ordinary
  *overfitting to phrasing* (a model that has simply got used to how the test is worded). You
  will also explain why, in the end, that does not matter.

## 2. Why This Matters

{{part:16}} has spent six chapters on techniques whose value was proved by benchmark numbers.
Think of chain-of-thought's gains ({{cite:wei2022cot}}, {{cite:sprague2024tocot}}). Think of
test-time scaling ({{cite:brown2024monkeys}}, {{cite:snell2024testtime}}), process supervision
({{cite:lightman2023verify}}) and reasoning-trained models ({{cite:deepseek2025r1}}). Every one
of those arguments rests on scores. This chapter asks a simple question: what is a score?

The answer is narrower than the way people use scores.
{{cite:mirzadeh2024gsmsymbolic}} took GSM8K, a well-known set of school maths word problems.
They turned its problems into templates and generated new versions, changing only the names
and the numbers. Performance moved around across those generated versions. That one
observation changes how you should read every *leaderboard* (a public ranking of models by
score). The number you see is one draw from a whole distribution of possible wordings. And
nobody publishes how wide that distribution is.

In plain words: a score is like one roll of a die. You see the number that came up, but you
are never told how many sides the die has.

{{sec:9-practical-example}} builds this experiment. It finds that the consequence is not a
small footnote. It is a coin flip. Take two models whose *true* abilities differ by $1.2$
points. Here "true" means averaged over every possible wording. The gap you actually measure
on one wording has a standard deviation of $1.4$ points. So on $21.5\%$ of wordings, the worse
model wins. A paper that generates one version of a benchmark and reports the winner has
roughly a one in five chance of naming the wrong one. Nobody made a mistake. The wording
simply picked the winner.

The fix is cheap. If you average eight wordings, you get the ranking right $99.2\%$ of the
time. What is *not* cheap, and is the more important finding, is this: running more trials per
question does not help. For a model that is sensitive to wording (a *form-sensitive* model),
$96.7\%$ of the score's variance comes from the wording and only $3.3\%$ from sampling.
*Variance* is a measure of how much a number jumps around. So a *confidence interval* (the
"plus or minus" range a paper puts around a score) computed from sampling alone is a tight
range around the wrong thing. In plain words: you have measured very precisely how well the
model did on this one wording, but that was not what you wanted to know.

The second half of the chapter is about contamination. It gives the most useful measurement
in the chapter, and also a genuine negative result. You cannot reliably detect contamination
from *familiarity signals* (signs that the model finds a test question oddly familiar).
{{sec:9-practical-example}} shows a detector's *precision* falling from $100\%$ to $38\%$ as
ordinary text starts to look like benchmark text. Precision here is the share of flagged
questions that really had leaked. And "ordinary text looks like benchmark text" is exactly the
situation real benchmarks are in. But you can *route around* the problem. Score a reworded copy
of the test. The reworded score estimates true ability at every level of contamination.

Then comes the negative result. That same gap between original and reworded scores is also
produced, almost exactly, by a completely clean model. This clean model has leaked nothing; it
has simply got used to the published wording. The test cannot tell the two apart. That is the
right note for {{part:16}} to end on. It is {{ch:rsn-vs-generation}}'s opening question (does a
model really reason, or does it just fit the surface?) arriving in its most practical form.

## 3. Prerequisites

You need the *paraphrase-consistency* criterion from {{ch:rsn-vs-generation}}. That criterion
says: ask the same question in different words and see whether the answer stays the same. This
chapter points that tool at whole benchmarks instead of single answers. You also need that
chapter's distinction between *computing* an answer and *fitting the surface form* (matching
patterns in how the question is written).

From {{ch:rsn-tool-assisted}}, the difference between a *specification* and *correctness*
carries over directly. A benchmark is a specification of what "good" means. A score measures
how well a model meets that specification, not how good it is at the real thing the
specification stands for. In plain words: a driving test checks whether you pass the driving
test, which is close to, but not the same as, whether you drive well.

From {{ch:rsn-supervision}}, you need the *lucky-chain rate*: how often a model reaches the right
final answer through wrong steps. It is the same kind of thing as contamination. Both are ways
to get a correct-looking result without the skill that the result is supposed to prove.

You also need basic statistics. That means *variance decomposition* (splitting the total spread
of a number into the parts that cause it), *standard error* (how uncertain an average is), and
one fact: averaging $k$ independent draws shrinks a standard deviation by $\sqrt{k}$. For
example, averaging four independent results halves the spread, because the square root of four
is two.

## 4. Intuitive Explanation

Suppose you want to know which of two students is better at algebra. You have one exam.

You give them the exam. One scores 72 and the other 70. What have you learned?

Very little. And the reason is not sampling error in the usual sense. You could give each
student a hundred attempts at those exact questions. That would narrow the measurement to a
fraction of a point. You would still not know which student is better at algebra. You would
only have measured how they do on *this exam*. An exam is a particular set of questions with
particular wordings. Change the names in the word problems, change the numbers, rephrase the
setups, and the scores move.

That movement is not noise of the "random, it averages out" kind. It is real and systematic. A
student who has drilled on problems phrased one way does better on that phrasing. So the exam's
exact wording is part of what you measured. It is tangled up with the thing you actually wanted
to measure.

Here is what decides how much this matters. Suppose the true difference between the students
is small: a point or two. That is the usual size of the difference between neighbouring entries
on a leaderboard. Now suppose the movement across rewordings is also a point or two. Then the
exam you happened to give picks the winner about as much as the students' ability does. In
plain words: the choice of exam paper is as important as who is actually better.

The fix is obvious once you see it. Give several versions of the exam and average the results.
The interesting question is how many versions. The answer in {{sec:9-practical-example}} is
that eight is enough to get a real $1.2$-point difference right $99\%$ of the time. For a
benchmark built from templates, this is almost free. You are only swapping names and numbers.

Several versions give you something even more valuable than the average. Compare one model's
*spread* across versions with another model's spread. A model whose score barely moves is
working on the problem itself. A model whose score swings by several points is partly reacting
to the wording. That spread directly measures {{ch:rsn-vs-generation}}'s question. It costs
nothing extra once you have the versions. And nobody reports it.

Now contamination. The worry is that a model has already seen the test set during training. Its
score would then reflect memory, not skill.

The natural instinct is to detect it. You might search the training data for the test items. Or
you might check whether the model finds the test items unusually unsurprising. Those methods
work when benchmark text is distinctive. They fail when it is not. And benchmark text built
from textbooks and exam papers is not distinctive at all. It looks like millions of other pages.

But you do not have to detect it. Memorising the answer to one specific wording does not help
on a different wording of the same problem. So score a reworded copy. Whatever leaked stops
mattering. The reworded score estimates the real skill either way. In plain words: if a student
stole last year's answer sheet, give them this year's paper with new numbers.

That is the good news. The bad news, and it is the last idea in {{part:16}}, is this. The gap
between the original score and the reworded score does not tell you *why* the gap exists. Take
a model that memorised a quarter of the test set. Take a clean model that merely learned the
benchmark's typical phrasing. They produce the same gap. The measurement cannot separate them.

That turns out to be acceptable, because both cases mean the same thing for you. Both are
scores that will not hold up on your own users' requests (your *traffic*). The difference
matters for deciding who to blame. It does not matter for deciding what to believe.

## 5. Formal Explanation

Now the same ideas in symbols. Let a benchmark be a set of $N$ items (questions). Each item has
a *latent* difficulty $d_i$. "Latent" means hidden: you cannot see it directly, but it shapes
the results. Let a *rendering* $v$ supply the surface forms, that is, the wording of every item.
The chance that model $m$ gets item $i$ right under rendering $v$ is:

$$p_{m,i,v} = \sigma\big(a_m - d_i + s_m \, \phi_{i,v}\big)$$ (eq:item-response)

Here $a_m$ is the model's content ability: how good it is at the actual maths. $\phi_{i,v}$ is
the effect that this rendering's wording has on this item. $s_m$ is how sensitive the model is
to surface form. The function sigma turns any number into a probability between 0 and 1. Higher
ability raises the chance; higher difficulty lowers it. This is an *item-response model*, a
standard formula from exam testing, with one extra term added. That extra term, sensitivity
times wording effect, is the whole subject of this chapter.

The quantity a benchmark is trying to estimate is ability averaged over all renderings:

$$\bar{A}_m = \mathbb{E}_{v,i}\big[\,p_{m,i,v}\,\big]$$ (eq:true-ability)

In plain words: the true ability is the average chance of a correct answer over every question
and every possible wording.

What a benchmark actually reports is a score on one rendering, with $T$ trials per item:

$$\hat{A}_{m,v} = \frac{1}{NT}\sum_{i,t} \mathbb{1}[\text{correct}]$$ (eq:score-is-a-draw)

This just counts the correct answers and divides by the number of attempts. Its variance splits
into two terms that behave completely differently:

$$\operatorname{Var}\big[\hat{A}_{m,v}\big] = \underbrace{\operatorname{Var}_v\big[\mathbb{E}_i\, p_{m,i,v}\big]}_{\text{rendering}} + \underbrace{\frac{\mathbb{E}[p(1-p)]}{NT}}_{\text{sampling}}$$ (eq:variance-decomposition)

The second term, the sampling part, falls as $1/NT$. Double the items or the trials and it gets
smaller. **The first term does not fall at all.** It is a property of the rendering you chose.
More items or more trials on that same rendering leave it untouched. Define the *form share*,
the fraction of the variance that comes from wording:

$$\rho_m = \frac{\operatorname{Var}_v\big[\mathbb{E}_i\, p_{m,i,v}\big]}{\operatorname{Var}\big[\hat{A}_{m,v}\big]}$$ (eq:form-variance-share)

When $\rho_m$ is near 1, almost all the spread comes from wording. Then a confidence interval
built from item-level sampling describes something almost entirely irrelevant to your
comparison. {{sec:9-practical-example}} measures $\rho = 96.7\%$ for a form-sensitive model.

When you compare two models, what matters is how the measured gap between them is spread out.
With one rendering:

$$\Pr\big[\hat{A}_{A,v} > \hat{A}_{B,v}\big] = \Phi\!\left(\frac{\bar{A}_A - \bar{A}_B}{\sigma_{\text{gap}}}\right)$$ (eq:ranking-stability)

Here the capital Greek letter Phi is the standard normal curve's cumulative probability: it turns "how many standard
deviations ahead" into "how likely to come out ahead". So the chance of getting the ranking
right depends on the true gap *relative to* $\sigma_{\text{gap}}$, the standard deviation of
the measured gap. Averaging $k$ renderings replaces $\sigma_{\text{gap}}$ with
$\sigma_{\text{gap}}/\sqrt{k}$. That is the entire recipe. It also says that the number of
renderings you need grows with the square of the precision you want.

Now contamination. Let a fraction $c$ of items be memorised. The model answers those correctly
on the *published* rendering whatever its ability. Separately, let a clean model have a
form-specific edge $\beta$. This is a boost that applies only to the published rendering,
because the model has got used to that wording. Then:

$$\hat{A}^{\text{pub}} = c + (1-c)\,\bar{A}, \qquad \hat{A}^{\text{new}} = \bar{A}$$ (eq:contamination-inflation)

$$\hat{A}^{\text{pub}}_{\beta} = \mathbb{E}\big[\sigma(a - d + \beta)\big], \qquad \hat{A}^{\text{new}}_{\beta} = \mathbb{E}\big[\sigma(a - d)\big]$$ (eq:form-fitting-inflation)

The first line says: the contaminated model gets the memorised share right for free, and the
rest at its normal rate, but on a new wording it falls back to its true ability. The second
line says the same for the form-fitted model: a boost on the old wording, none on the new one.

Both produce a positive gap (original minus reworded). And for suitable values of $c$ and
$\beta$ they produce *the same* gap. So:

$$\text{gap} = \hat{A}^{\text{pub}} - \hat{A}^{\text{new}}$$ (eq:contamination-signature)

estimates how much of the score depends on the published surface form. It does not identify
the mechanism behind it. It is still the useful number, because $\hat{A}^{\text{new}}$ is an
*unbiased* estimate of $\bar{A}$ under both stories. Unbiased means that on average it hits the
true value, with no systematic push up or down.

## 6. Mathematical Foundation

{{eq:variance-decomposition}} has three consequences that are worth spelling out.

**More items do not replace more renderings.** Items and trials both appear in the sampling
term. Neither appears in the rendering term. A benchmark with $10{,}000$ items in one wording
has a tighter sampling interval than one with $500$. But it has exactly the same rendering
variance. This is why benchmarks have grown bigger without becoming more reliable. In plain
words: asking the same student twenty times more questions, all written by the same examiner,
does not remove that examiner's style from the result.

**The renderings must be *independent* renderings.** Suppose your variants all come from one
template with names swapped in. Then they share whatever that template's phrasing adds. You
measure $\operatorname{Var}_v$ over a narrower range of wordings than the one you care about.
The one you care about is the range of phrasings your users will actually write. So template
variance is a *lower bound* on real variance: the real spread is at least this big, and
probably bigger. Read {{cite:mirzadeh2024gsmsymbolic}}'s result in that light.

**The number of renderings you need grows with the square of the precision.** From
{{eq:ranking-stability}}, telling apart a gap of $\delta$ at a given confidence needs
$k \propto (\sigma_{\text{gap}}/\delta)^2$ renderings. If you want to detect a gap half as big,
you need four times as many renderings. Leaderboards claim to separate models by tenths of a
point using $k = 1$, a single rendering. That is not a small error. It is off by a wide margin.

Now the contamination arithmetic. From {{eq:contamination-inflation}}, the gap caused by
memorisation is $c(1 - \bar{A})$. It grows with contamination. It is also larger for weaker
models. A weak model gets more questions wrong, so it has more room (*headroom*) for memorised
answers to fill. In plain words: a cheat sheet helps a failing student far more than a top
student. That has an uncomfortable consequence. **Contamination inflates weak models more than
strong ones.** So it squeezes apparent differences together at the top of a leaderboard, and it
can reshuffle the middle.

For the problem of telling the two causes apart (the *identifiability* problem), set the two
gaps equal:

$$c\,(1 - \bar{A}) \;=\; \mathbb{E}\big[\sigma(a - d + \beta)\big] - \mathbb{E}\big[\sigma(a - d)\big]$$ (eq:gap-is-not-identifiable)

For any $c$ there is a $\beta$ that solves this, and the other way round. The gap is one number,
and you are asking it to pin down two unknowns. No amount of care in measuring it can help. In
plain words: if you only know that two numbers add to 10, you cannot tell whether they are 3
and 7 or 5 and 5. Telling contamination from form-fitting needs a different kind of observation.
That could be item-level familiarity signals, access to the training data, or a held-out test
set written after the model's *cutoff* (the date its training data ends). The first of these is
what {{sec:9-practical-example}} shows failing in exactly the situation that matters.

## 7. Internal Mechanics

### 7.1 Why rendering variance is not sampling noise

It is tempting to treat the spread across renderings as just another source of noise to
average away. In practice that is mostly the right response. But the two are different in kind.
The difference shows up when you ask what the average actually means.

Sampling noise is *zero-mean* around the quantity you care about: it pushes up as often as down,
so it cancels out. Rendering variance is zero-mean around $\bar{A}$ *only if you average over
the same range of wordings that your users produce*. Suppose your benchmark's renderings come
from a narrower or differently shaped range. Perhaps they were all written by the same
annotators, all in one style, all with the same range of numbers. Then the average over
renderings is an unbiased estimate of ability *on that range*. For anything else it is biased.

So {{eq:true-ability}} is only as meaningful as the range of wordings behind it. "Average over
renderings" reduces the spread. It does not remove the bias. In plain words: averaging many
exams written by one teacher tells you how students do on that teacher's exams, not on
everyone's.

### 7.2 The spread is the more informative statistic

With $k$ renderings you can report a mean and a standard deviation. Leaderboards want the mean.
But the standard deviation directly estimates $s_m$ in {{eq:item-response}}: how much the
surface form enters the model's computation. So it measures exactly the thing that
{{ch:rsn-vs-generation}} said plain accuracy could not measure.

{{sec:9-practical-example}} finds form shares of $38.8\%$ and $96.7\%$ for two models of nearly
equal ability. That is a large, cheap, reportable difference in *robustness* (how well a model
holds up when conditions change). It predicts which model will cope with traffic that does not
look like the benchmark.

### 7.3 What contamination does to the shape of a score

Memorisation does not lift every question equally. It applies only to the items that leaked.
Those are usually the older, more widely copied ones. So contamination goes hand in hand with
an item's age and with how often the problem appears on the web.

So the practical sign of contamination is not only a higher average. It is a *changed
difficulty profile*. A contaminated model solves some hard items it should not be able to solve,
while still failing easy ones. Its item-by-item scores therefore fit {{eq:item-response}}
badly. The *residuals* from an item-response fit (the leftover differences between what the
formula predicts and what the model actually did) are an under-used diagnostic. Unlike a
familiarity signal, they need no access to training data. In plain words: a student who gets
the hardest question right but misses the easy ones has probably seen the hard one before.

### 7.4 Why a reworded benchmark is not a solved problem

The recipe "score a reworded copy" assumes the rewording keeps the difficulty the same. Usually
it does not, exactly. Larger numbers make the arithmetic harder. Rephrasing can remove or add
ambiguity. A template can produce broken or trivial cases. {{cite:mirzadeh2024gsmsymbolic}}'s
templates are careful about this, and it is the main engineering cost of the approach.

Here is the check. A *clean, form-insensitive* model should score the same on both renderings.
{{sec:9-practical-example}}'s clean model has gaps of $-0.1\%$ and $-0.2\%$. That is what a
rewording that preserves difficulty looks like: essentially no change. If a model you have good
reason to trust shows a steady gap, the rewording changed the task.

### 7.5 The reliability gap

The *reliability gap* is the difference between a model's benchmark accuracy and how reliable
it is in real use (in *production*). This part of the book has listed the reasons for it.
Benchmarks measure one rendering ({{eq:variance-decomposition}}). They score final answers, not
the working ({{ch:rsn-supervision}}). They test a specification, not true correctness
({{ch:rsn-tool-assisted}}). And they may be contaminated ({{eq:contamination-signature}}).

Every one of those pushes in the same direction: benchmark scores are too optimistic. And they
add up. Take a system reported at $80\%$. It was measured on one rendering, scored only on final
answers, against a partial specification, with unknown contamination. Nobody has estimated its
expected production number, and nothing in the reported figure limits how low that number
could be.

## 8. Implementation

There are two listings. The first builds {{cite:mirzadeh2024gsmsymbolic}}'s experiment. It asks
not whether scores move, but whether *conclusions* move. The second shows what a leaked benchmark
looks like from the inside. It also shows what the obvious detector can and cannot tell apart.

```python {tier=A name=score-is-a-draw}
"""A benchmark score is a draw from a distribution nobody reports.

cite:mirzadeh2024gsmsymbolic generated GSM8K problems from templates, varying
only names and numbers, and found performance varying across the generated
variants -- which means the single number everyone quotes is one sample from a
spread whose width is not published.

This listing builds that experiment. Problems have a latent difficulty; a model's
chance on an item depends on that difficulty AND on the surface form, because
ch:rsn-vs-generation established that models are partly fitted to surface form
rather than purely to content. Two models are given the same mean ability and
different sensitivities to form (eq:score-is-a-draw).

The question is not whether the scores move. It is whether the CONCLUSIONS move.
"""
import numpy as np

rng = np.random.default_rng(1289)

N_ITEMS = 400            # items in the benchmark
N_VARIANTS = 200         # surface renderings of the same benchmark
N_TRIALS = 40            # attempts per item, to separate model noise from form


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


# Latent item difficulty, shared by every model and every surface form.
difficulty = rng.normal(size=N_ITEMS)
# Each surface form perturbs each item by an amount specific to that form.
form_effect = rng.normal(size=(N_VARIANTS, N_ITEMS))


class Model:
    """ability: how good it is at the content. sensitivity: how much the surface
    form moves it. Two models can have identical ability and very different
    sensitivity, which is exactly ch:rsn-vs-generation's distinction."""

    def __init__(self, name, ability, sensitivity):
        self.name, self.ability, self.sensitivity = name, ability, sensitivity

    def p(self, variant):
        return sigmoid(self.ability - difficulty
                       + self.sensitivity * form_effect[variant])

    def score(self, variant):
        p = self.p(variant)
        return float(np.mean(rng.random((N_TRIALS, N_ITEMS)) < p))

    def true_ability(self):
        """What the model would score averaged over ALL surface forms -- the
        quantity a benchmark is trying to estimate."""
        p = sigmoid(self.ability - difficulty[None, :]
                    + self.sensitivity * form_effect)
        return float(p.mean())


TARGET_GAP = 0.012        # how much better model A really is

B = Model("model B", 0.55, 2.0)      # form-sensitive
# Solve for A's content ability so that its TRUE ability -- averaged over every
# rendering -- is exactly TARGET_GAP above B's. Fixing the quantity we are
# trying to estimate is what makes the rest of the listing a measurement rather
# than a demonstration.
lo, hi = 0.0, 3.0
for _ in range(40):
    mid = (lo + hi) / 2
    if Model("t", mid, 0.25).true_ability() < B.true_ability() + TARGET_GAP:
        lo = mid
    else:
        hi = mid
A = Model("model A", (lo + hi) / 2, 0.25)   # genuinely better, robust to form

print(f"{N_ITEMS} items, {N_VARIANTS} surface renderings of the same benchmark,")
print(f"{N_TRIALS} attempts per item. The items and their difficulties never")
print("change; only the wording does.")
print()
print(f"{'model':>10}{'true ability':>15}{'form':>10}{'mean score':>13}"
      f"{'sd':>8}{'min':>8}{'max':>8}")
print(f"{'':>10}{'(all forms)':>15}{'sensitivity':>10}{'':>13}{'':>8}"
      f"{'':>8}{'':>8}")
print("-" * 72)

scores = {}
for m in (A, B):
    s = np.array([m.score(v) for v in range(N_VARIANTS)])
    scores[m.name] = s
    print(f"{m.name:>10}{m.true_ability():>15.2%}{m.sensitivity:>10.2f}"
          f"{s.mean():>13.1%}{s.std():>8.1%}{s.min():>8.1%}{s.max():>8.1%}")

sa, sb = scores["model A"], scores["model B"]

print()
print()
print("The comparison a paper reports: one benchmark, one number each.")
print("Which model wins depends on which rendering you happened to publish.")
print()
wins_a = float(np.mean(sa > sb))
gap = sa - sb
print(f"{'quantity':>46}{'value':>10}")
print("-" * 56)
print(f"{'model A ahead on true ability by':>46}"
      f"{A.true_ability() - B.true_ability():>+10.2%}")
print(f"{'variants where model A scores higher':>46}{wins_a:>10.1%}")
print(f"{'mean measured gap (A - B)':>46}{gap.mean():>+10.1%}")
print(f"{'sd of the measured gap':>46}{gap.std():>10.1%}")
print(f"{'largest gap in A''s favour':>46}{gap.max():>+10.1%}")
print(f"{'largest gap in B''s favour':>46}{gap.min():>+10.1%}")

print()
print()
print("How many surface renderings do you need before the ranking is stable?")
print("Average k renderings and ask how often the winner is the right one.")
print()
print(f"{'renderings averaged':>21}{'correct ranking':>18}{'sd of gap':>12}")
print("-" * 51)
stab = {}
for k in (1, 2, 4, 8, 16, 32):
    idx = rng.integers(0, N_VARIANTS, size=(4000, k))
    ga = sa[idx].mean(1)
    gb = sb[idx].mean(1)
    stab[k] = (float(np.mean(ga > gb)), float((ga - gb).std()))
    print(f"{k:>21}{stab[k][0]:>18.1%}{stab[k][1]:>12.1%}")

print()
print()
print("And the part that is usually invisible: how much of the measured spread")
print("is the SURFACE FORM rather than sampling noise in the model?")
print()
print(f"{'model':>10}{'total sd':>12}{'sd from':>12}{'sd from':>12}"
      f"{'form share':>13}")
print(f"{'':>10}{'':>12}{'sampling':>12}{'form':>12}{'of variance':>13}")
print("-" * 59)
decomp = {}
for m in (A, B):
    v = 0
    p = sigmoid(m.ability - difficulty[None, :] + m.sensitivity * form_effect)
    per_form_mean = p.mean(1)
    sd_form = float(per_form_mean.std())
    # Sampling sd of a mean over N_ITEMS x N_TRIALS Bernoulli draws.
    sd_samp = float(np.sqrt((p * (1 - p)).mean() / (N_ITEMS * N_TRIALS)))
    tot = float(np.sqrt(sd_form ** 2 + sd_samp ** 2))
    decomp[m.name] = (tot, sd_samp, sd_form, sd_form ** 2 / tot ** 2)
    print(f"{m.name:>10}{tot:>12.2%}{sd_samp:>12.2%}{sd_form:>12.2%}"
          f"{decomp[m.name][3]:>13.1%}")

print(f"""
The first table contains the result this listing exists for, and it is in the
first two columns rather than in the spread.

Model A's true ability -- its score averaged over every surface rendering, which
is the quantity a benchmark is trying to estimate -- is {A.true_ability():.2%}.
Model B's is {B.true_ability():.2%}. **A is the better model**, by
{A.true_ability() - B.true_ability():.2%}.

Now look at what a single benchmark reports. A scores between {sa.min():.1%} and
{sa.max():.1%} depending on the rendering; B scores between {sb.min():.1%} and
{sb.max():.1%}. Those ranges overlap heavily, and on {1 - wins_a:.1%} of
renderings B comes out ahead.

So a paper that generates one version of a benchmark, runs both models on it, and
reports the winner has roughly a {1 - wins_a:.0%} chance of reporting the wrong
one -- not through any error, and not because the benchmark is bad, but because
the score is a draw and nobody reports the spread it was drawn from
(eq:score-is-a-draw).

The measured gap has mean {gap.mean():+.1%} and standard deviation
{gap.std():.1%}, ranging from {gap.min():+.1%} to {gap.max():+.1%}. A difference
of a couple of points between two models on one benchmark rendering is inside
that noise, and differences of a couple of points are what most leaderboard
positions are made of.

The second table says what it would take to fix, and the answer is cheap.
Averaging {2} renderings gets the ranking right {stab[2][0]:.1%} of the time,
{8} gets {stab[8][0]:.1%}, and {32} gets {stab[32][0]:.1%}. The standard
deviation of the gap falls as 1/sqrt(k), as it must.

Generating thirty-two renderings of a template-based benchmark costs almost
nothing -- it is the substitution of names and numbers -- and it converts a
coin-flip ranking into a reliable one. cite:mirzadeh2024gsmsymbolic's contribution
is exactly this machinery, and the reason to adopt it is not that it makes models
look worse. It is that it makes comparisons mean something.

The third table explains why more attempts per item does NOT fix this, which is
the mistake the confidence intervals in most papers make.

For model B, {decomp['model B'][3]:.1%} of the score variance comes from the
surface form and only the remainder from sampling. Running more trials per item
shrinks the sampling term and leaves the form term untouched, so the confidence
interval gets narrower around a number that is still a draw from a distribution
of width {decomp['model B'][2]:.2%}.

**A confidence interval computed from item-level sampling is an interval on the
wrong quantity.** It tells you how precisely you measured performance on THIS
rendering. It says nothing about how much the rendering itself moved the result,
and for a form-sensitive model that is most of the variance.

Compare the two models' form shares: {decomp['model A'][3]:.1%} for A against
{decomp['model B'][3]:.1%} for B. That difference is measurable, it is a direct
estimate of ch:rsn-vs-generation's "is the surface form entering the
computation", and it comes free with the renderings you generated for the
ranking. **The spread across paraphrases is a better model-quality signal than
the mean across them**, and it is the number that is never reported.""")
```

The second listing turns to contamination.

```python {tier=A name=contamination-signature}
"""What a leaked benchmark looks like from the inside.

Contamination is usually discussed as an integrity problem. It is also a
measurement problem with a specific signature, and this listing looks for that
signature (eq:contamination-signature).

Three models are compared. One is clean. One has memorised a fraction of the test
set -- it answers those items correctly regardless of ability, and that
memorisation does not transfer to a rewording. One is clean but heavily fitted to
the surface form of the benchmark, in ch:rsn-vs-generation's sense.

The last of the three is the reason this listing is not a detector-building
exercise. Two of these models are behaving completely differently and, on the
measurement everyone reaches for, they look the same.
"""
import numpy as np

rng = np.random.default_rng(1381)

N_ITEMS = 3000
N_TRIALS = 12
ABILITY = 0.55


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


difficulty = rng.normal(size=N_ITEMS)
form_orig = rng.normal(size=N_ITEMS)      # the published wording
form_new = rng.normal(size=N_ITEMS)       # an equivalent rewording


def accuracy(ability, fit_bonus, form, memorised=None, published=True):
    """`fit_bonus` is an advantage the model has ON THE PUBLISHED WORDING ONLY --
    features of that specific phrasing that it learned and that do not transfer.
    That is what "fitted to the surface form" means, and it is a different thing
    from being noisy across forms: it is a systematic edge on one rendering."""
    p = sigmoid(ability - difficulty + 0.3 * form
                + (fit_bonus if published else 0.0))
    if memorised is not None and published:
        p = np.where(memorised, 1.0, p)
    hit = rng.random((N_TRIALS, N_ITEMS)) < p
    return float(hit.mean())


def familiarity(memorised, noise):
    """The signal a contamination detector uses: memorised items look more
    'familiar' -- lower perplexity, higher n-gram overlap with training data.
    `noise` is how much ordinary text also looks familiar."""
    return memorised * 1.0 + noise * rng.normal(size=N_ITEMS)


def auroc(s, y, n=200000):
    a = rng.choice(s[y], n)
    b = rng.choice(s[~y], n)
    return float(np.mean(a > b) + 0.5 * np.mean(a == b))


CONTAM = 0.25
mem = rng.random(N_ITEMS) < CONTAM

MODELS = [
    ("clean", ABILITY, 0.0, None),
    ("contaminated 25%", ABILITY, 0.0, mem),
    ("clean, form-fitted", ABILITY, 0.75, None),
]

print(f"{N_ITEMS} items, {N_TRIALS} attempts each. All three models have the")
print(f"same underlying ability. The contaminated one has memorised {CONTAM:.0%}")
print("of the test set; the form-fitted one has memorised nothing.")
print()
print(f"{'model':>22}{'published':>12}{'reworded':>11}{'gap':>9}")
print(f"{'':>22}{'benchmark':>12}{'benchmark':>11}{'':>9}")
print("-" * 54)

res = {}
for name, ab, sens, m in MODELS:
    o = accuracy(ab, sens, form_orig, m, published=True)
    # Neither memorisation nor a form-specific edge survives a rewording.
    n = accuracy(ab, sens, form_new, m, published=False)
    res[name] = (o, n, o - n)
    print(f"{name:>22}{o:>12.1%}{n:>11.1%}{o - n:>+9.1%}")

print()
print()
print("The measurement everyone reaches for: a familiarity signal. How well")
print("does it separate memorised items from the rest, as ordinary text gets")
print("more familiar-looking?")
print()
print(f"{'detector noise':>16}{'AUROC on':>12}{'items flagged':>16}"
      f"{'of those,':>13}")
print(f"{'':>16}{'memorised':>12}{'at 10% rate':>16}{'truly leaked':>13}")
print("-" * 57)
det = {}
for noise in (0.3, 0.6, 1.0, 1.6, 2.5):
    s = familiarity(mem, noise)
    a = auroc(s, mem)
    thr = np.quantile(s, 0.90)
    flagged = s >= thr
    prec = float(np.mean(mem[flagged]))
    det[noise] = (a, prec)
    print(f"{noise:>16.1f}{a:>12.2f}{'10.0%':>16}{prec:>13.1%}")

print()
print()
print("The alternative: score the benchmark, then score a reworded copy, and")
print("look at the gap. Sweep how much of the test set is contaminated.")
print()
print(f"{'contamination':>15}{'published':>12}{'reworded':>11}{'gap':>9}"
      f"{'true ability':>15}")
print("-" * 62)
sweep = {}
for c in (0.0, 0.05, 0.10, 0.25, 0.50):
    mm = rng.random(N_ITEMS) < c
    o = accuracy(ABILITY, 0.0, form_orig, mm, published=True)
    n = accuracy(ABILITY, 0.0, form_new, mm, published=False)
    sweep[c] = (o, n, o - n)
    print(f"{c:>15.0%}{o:>12.1%}{n:>11.1%}{o - n:>+9.1%}{n:>15.1%}")

print()
print()
print("Can the gap tell contamination from ordinary form-fitting? Sweep the")
print("form-specific edge on a CLEAN model and compare the gaps it produces.")
print()
print(f"{'form-specific edge':>20}{'published':>12}{'reworded':>11}{'gap':>9}")
print("-" * 52)
fs = {}
for sens in (0.0, 0.25, 0.5, 0.75, 1.2):
    o = accuracy(ABILITY, sens, form_orig, None, published=True)
    n = accuracy(ABILITY, sens, form_new, None, published=False)
    fs[sens] = (o, n, o - n)
    print(f"{sens:>20.2f}{o:>12.1%}{n:>11.1%}{o - n:>+9.1%}")

c_gap = res["contaminated 25%"][2]
f_gap = res["clean, form-fitted"][2]
clean_gap = res["clean"][2]
print(f"""
The first table is the signature. All three models have the same underlying
ability, and on the published benchmark they score {res['clean'][0]:.1%},
{res['contaminated 25%'][0]:.1%} and {res['clean, form-fitted'][0]:.1%}.

On a reworded copy of the same benchmark -- same problems, same difficulties, new
surface -- they score {res['clean'][1]:.1%}, {res['contaminated 25%'][1]:.1%} and
{res['clean, form-fitted'][1]:.1%}.

The clean model's gap is {clean_gap:+.1%}. The contaminated model's is
{c_gap:+.1%}. **That difference is the whole of what a benchmark score was
measuring**, and it appears only because a second rendering existed to compare
against.

The second table is why the usual detector is not enough on its own. A
familiarity signal -- low perplexity on the test item, n-gram overlap with the
training corpus -- separates memorised items well when ordinary text does not look
familiar (AUROC {det[0.3][0]:.2f} at low noise) and poorly when it does
({det[2.5][0]:.2f}). At a 10% flag rate the precision falls from
{det[0.3][1]:.1%} to {det[2.5][1]:.1%}.

The noise level is not a knob you control. It is how much your model's training
data resembles benchmark prose, and for benchmarks assembled from textbooks, exam
papers and web text it resembles it a great deal. Familiarity detectors work best
exactly where contamination is least likely and worst where it is most likely.

The third table is the practical instrument, and its virtue is that it needs no
access to the training data at all. Sweeping contamination from {0:.0%} to
{0.5:.0%}, the published score climbs from {sweep[0.0][0]:.1%} to
{sweep[0.5][0]:.1%} while the reworded score stays at roughly
{sweep[0.5][1]:.1%} -- because memorisation does not survive a rewording. The gap
tracks contamination almost linearly: {sweep[0.05][2]:+.1%}, {sweep[0.1][2]:+.1%},
{sweep[0.25][2]:+.1%}, {sweep[0.5][2]:+.1%}.

And the reworded column is a direct estimate of the model's true ability at every
contamination level, which is the useful part. **You cannot easily detect
contamination, but you can route around it**: report the reworded score and the
question of what leaked stops mattering.

Now the fourth table, which is the reason this listing does not end with a
recommended detector.

A CLEAN model with a form-specific edge of {0.5} produces a gap of
{fs[0.5][2]:+.1%}. The model that memorised {CONTAM:.0%} of the test set produces
{c_gap:+.1%}. Those are the same number to within a rounding error, and the two
models have nothing whatever in common: one has memorised a quarter of the test
set and the other has memorised none of it.

The whole sweep says the same: gaps of {fs[0.25][2]:+.1%}, {fs[0.5][2]:+.1%},
{fs[0.75][2]:+.1%} and {fs[1.2][2]:+.1%} from a clean model, against
{sweep[0.05][2]:+.1%} to {sweep[0.5][2]:+.1%} from contamination. The two ranges
sit on top of each other.

So the original-minus-reworded gap does NOT measure contamination. It measures
how much of the score depends on the specific surface form that was published,
and memorisation is one way to acquire that dependence while ordinary
overfitting to phrasing is another (eq:contamination-signature). The test cannot
separate them, and this listing has no measurement that can.

Which is, on reflection, the right conclusion rather than a limitation, because
the two failures have the same consequence. A score inflated by memorised answers
and a score inflated by surface-form fitting are both scores that will not
reproduce on your traffic. The distinction matters for assigning blame and not
for deciding whether to trust the number.

That gives the operating procedure for reading any reasoning benchmark, and it is
the same one ch:rsn-vs-generation arrived at from a completely different
direction. Do not ask whether the benchmark leaked. Ask what the model scores on
a rendering that did not exist when it was trained -- and treat the difference
between the two numbers as the size of the claim you should discount, whatever
produced it.""")
```

## 9. Practical Example

The first listing has $400$ items, $200$ surface renderings of the same benchmark, and $40$
attempts per item. The items and their difficulties never change. Only the wording does. Model
A's content ability is solved for numerically, by trial and error in the code. The goal is that
its *true* ability, averaged over every rendering, is exactly $1.2$ points above model B's.

```
     model   true ability      form   mean score      sd     min     max
              (all forms)sensitivity                                     
------------------------------------------------------------------------
   model A         59.10%      0.25        59.1%    0.4%   58.0%   60.2%
   model B         57.90%      2.00        57.9%    1.6%   54.0%   62.7%
```

A is the better model. But look at the range. B scores anywhere from $54.0\%$ to $62.7\%$
depending on which rendering you publish. A scores from $58.0\%$ to $60.2\%$. In plain words:
B's best day beats A's best day, even though A is better on average.

```
                                      quantity     value
--------------------------------------------------------
              model A ahead on true ability by    +1.20%
          variants where model A scores higher     78.5%
                     mean measured gap (A - B)     +1.1%
                        sd of the measured gap      1.4%
```

On $21.5\%$ of renderings, the *worse* model wins. A paper that generates one version of a
benchmark and reports the winner has roughly a one-in-five chance of naming the wrong one. That
is not because anyone made an error, and not because the benchmark is bad. It is because the
score is a draw, and nobody reports the spread it came from ({{eq:score-is-a-draw}}).

The measured gap has a standard deviation of $1.4$ points, while the true gap is $1.2$. The
noise is bigger than the signal. Differences of a couple of points on one benchmark rendering
sit inside that noise. And differences of a couple of points are what most leaderboard positions
are made of.

```
  renderings averaged   correct ranking   sd of gap
---------------------------------------------------
                    1             78.8%        1.4%
                    2             87.2%        1.0%
                    8             99.2%        0.5%
                   32            100.0%        0.2%
```

Eight renderings get the ranking right $99.2\%$ of the time. For a template-built benchmark that
just means swapping names and numbers. It turns a near coin flip into a reliable comparison.
This is what {{cite:mirzadeh2024gsmsymbolic}}'s machinery is for. The reason to adopt it is not
that it makes models look worse. It is that it makes comparisons mean something.

The last table is the one that changes how you should read confidence intervals:

```
     model    total sd     sd from     sd from   form share
                          sampling        form  of variance
-----------------------------------------------------------
   model A       0.45%       0.35%       0.28%        38.8%
   model B       1.62%       0.29%       1.60%        96.7%
```

For model B, $96.7\%$ of the score variance is the rendering and $3.3\%$ is sampling. Running
more trials per item shrinks the second part and leaves the first untouched. So the interval
gets tighter around a number that is still a draw from a spread of width $1.60\%$. **A
confidence interval computed from item-level sampling is a precise interval on the wrong
quantity** ({{eq:variance-decomposition}}). In plain words: it is like weighing yourself very
accurately on a scale that is set wrong.

And compare the two form shares: $38.8\%$ against $96.7\%$. That difference is a direct, free
estimate of how much the surface form enters each model's computation. It answers
{{ch:rsn-vs-generation}}'s question with data you already generated. And it is never reported.

The second listing gives three models the same underlying ability. One is clean. One has
memorised $25\%$ of the test set. One is clean but has a steady edge on the published phrasing,
with no memorisation at all.

```
                 model   published   reworded      gap
                         benchmark  benchmark         
------------------------------------------------------
                 clean       61.4%      61.5%    -0.1%
      contaminated 25%       70.9%      61.5%    +9.5%
    clean, form-fitted       74.8%      61.6%   +13.2%
```

The reworded column recovers the true ability in all three cases. The published column ranks
the *clean* model last, which is backwards.

The obvious detector does not rescue this:

```
  detector noise    AUROC on   items flagged    of those,
                   memorised     at 10% rate truly leaked
---------------------------------------------------------
             0.3        0.99           10.0%       100.0%
             1.0        0.75           10.0%        59.0%
             2.5        0.60           10.0%        38.0%
```

The *AUROC* column measures how well the detector's score separates memorised items from the
rest: 1.0 is perfect and 0.5 is no better than guessing. A familiarity signal separates
memorised items well when ordinary text does not look familiar. It separates them poorly when
ordinary text does. The noise level is not a knob you control. It is how much your training
data looks like benchmark prose. For benchmarks built from textbooks and exam papers, it looks a
great deal like it. **Familiarity detectors work best where contamination is least likely and
worst where it is most likely.**

Now sweep the amount of contamination instead:

```
  contamination   published   reworded      gap   true ability
--------------------------------------------------------------
             0%       61.3%      61.4%    -0.2%          61.4%
             5%       63.2%      61.6%    +1.6%          61.6%
            25%       71.2%      61.4%    +9.8%          61.4%
            50%       80.6%      61.2%   +19.4%          61.2%
```

The published score climbs from $61.3\%$ to $80.6\%$ while the reworded score stays flat. The
reworded score directly estimates true ability at every level. **You cannot easily detect
contamination, but you can route around it.**

And then the result that closes {{part:16}}:

```
  form-specific edge   published   reworded      gap
----------------------------------------------------
                0.00       61.4%      61.6%    -0.2%
                0.25       65.8%      61.1%    +4.7%
                0.50       70.8%      61.2%    +9.6%
                1.20       81.2%      61.6%   +19.6%
```

A clean model with a form-specific edge of $0.5$ produces a gap of $+9.6\%$. The model that
memorised a quarter of the test set produces $+9.5\%$. Those are the same number to within a
rounding error. Yet the two models have nothing at all in common. Across the sweep, the clean
model's gaps ($+4.7$ to $+19.6$) sit right on top of contamination's gaps ($+1.6$ to $+19.4$).

So the gap does not measure contamination. It measures how much of the score depends on the
published surface form. Memorisation is one route to that dependence. Ordinary overfitting to
phrasing is another ({{eq:gap-is-not-identifiable}}).

That is the right conclusion, not a weakness, because the two failures have the same
consequence. Both are scores that will not hold up on your traffic. The difference matters for
assigning blame, not for deciding what to believe.

## 10. Production Considerations

Never compare two models on one rendering. Generate at least eight, average them, and report the
spread. {{sec:9-practical-example}} puts the cost at swapping names and numbers. It puts the
benefit at raising ranking accuracy from $78.8\%$ to $99.2\%$.

Report the standard deviation across renderings next to the mean. It is your robustness number.
It is free once you have the renderings. And it predicts behaviour on traffic that does not look
like your benchmark.

Do not quote a confidence interval computed from item-level sampling unless you have also
measured the form share. For a form-sensitive model, that interval covers only $3\%$ of the
variance ({{eq:form-variance-share}}).

Build your own evaluation set from your own traffic, dated after your model's cutoff. This is
the only kind of test set that is contamination-proof by the way it is built. It is also the
only one that measures the kind of questions you actually get.

Score a reworded copy of any public benchmark you rely on. Treat the gap as the discount on the
claim: how much you should knock off the headline number. You do not need to know whether the
benchmark leaked.

Watch the reliability gap on purpose. Track the same tasks in benchmark form and in production
form. Record the difference as a standing metric, so you do not discover it in the middle of an
incident.

## 11. Common Mistakes

**Comparing two models on a single benchmark rendering.** With a $1.2$-point true gap, you have
a one-in-five chance of getting the ranking wrong. Smaller gaps are worse.

**Adding items instead of renderings.** Both reduce the sampling term. Neither touches the
rendering term ({{eq:variance-decomposition}}).

**Quoting a sampling confidence interval as if it limited the score.** It only limits
performance on that one rendering. That is not the quantity you care about.

**Trusting a contamination detector on benchmark-like text.** {{sec:9-practical-example}} shows
precision falling to $38\%$ exactly where the risk is highest.

**Reading a large original-versus-reworded gap as proof of contamination.** A clean,
form-fitted model produces an identical gap ({{eq:gap-is-not-identifiable}}).

**Assuming a rewording keeps the difficulty the same.** Check it against a model you trust to
be form-insensitive. A steady gap there means the rewording changed the task, not the model.

**Treating template variance as the full picture.** Templates share phrasing. So their spread
is a lower bound on the spread across the phrasings users actually write.

## 12. Failure Modes

*Leaderboard churn without any real change in ability.* Models swap places between evaluations
only because the test was reworded. People then report this as progress or as a step backwards.

*Optimising against a rendering.* If you keep tuning a model on one benchmark, you tune it
toward that rendering's phrasing. That raises the published score and the form share together.
It looks exactly like improvement until someone tries a reworded version.

*Contamination squeezing the top of a leaderboard.* From {{sec:6-mathematical-foundation}}, the
inflation is $c(1 - \bar{A})$. It is larger for weaker models. So contamination narrows the
apparent gaps and can reshuffle the middle of a ranking.

*Silent difficulty drift in generated variants.* A template that produces harder questions makes
every model look worse. People then wrongly read that as a finding about robustness.

*The reliability gap discovered in production.* Benchmark optimism adds up across four sources:
one rendering, answer-only scoring, a partial specification and contamination. None of the four
shows up in the reported number.

## 13. Alternatives

**Held-out sets created after the cutoff.** These are contamination-proof by the way they are
built, and they are the only fully reliable option. The cost is that they expire. The model you
evaluate next year needs a new one.

**Private test sets with submission APIs.** Here the test stays secret and you send your model's
answers to the maintainers for scoring. This prevents direct contamination. It does not stop
indirect leaks through published examples. It also makes the reworded-copy measurement
impossible for anyone outside the maintainers.

**Adversarial or perturbed benchmarks.** This is {{cite:mirzadeh2024gsmsymbolic}}'s approach in
general form: measure the model under many small changes to the questions, not under one
rendering. This is this chapter's recommendation. It needs the difficulty-preservation check
from {{sec:7-internal-mechanics}}.

**Production traffic evaluation.** This tests the exact kind of questions you actually care
about. The cost is that you need correct answers (labels) for them, and you only measure what
your users already send.

**Human preference comparisons.** People compare two models' outputs side by side instead of
scoring answers right or wrong. This avoids rendering variance. But it brings in the problem of
people disagreeing with each other, which {{part:9}} covers. You get different failure modes,
not fewer.

## 14. Evaluation

Report the mean, the standard deviation, and the number of renderings. That is three numbers.
The second and third are what make the first one meaningful.

Report the form share $\rho$ ({{eq:form-variance-share}}). It takes one extra calculation over
data you already have. It is the robustness measurement this part of the book has been asking
for since {{ch:rsn-vs-generation}}.

Report a reworded score next to every public-benchmark score, and the gap between them. That gap
is the discount, whatever caused it.

For any claim that one model ranks above another, state the *resolution*: what is the smallest
true gap your number of renderings can reliably detect? {{eq:ranking-stability}} turns this into
a calculation rather than a guess.

And before drawing conclusions from anyone else's gap, check the rewording itself on a model
known to be form-insensitive.

## 15. Advanced Concepts

**Item-response residuals as a contamination diagnostic.** You can fit {{eq:item-response}} and
look at which items a model does unexpectedly well on. This gives a signal that needs no access
to training data. It is also not confused by form-fitting in the way the overall gap is. The
reason is that memorisation hits specific items, while form-fitting spreads across all of them.
{{maturity:EMERGING}} and under-used.

**Rendering distributions as a specification.** {{eq:true-ability}} only means something
relative to a chosen range of wordings. So a benchmark should spell out that range as carefully
as it spells out its questions. Almost none do. This is where the field's measurement practice
is weakest.

**Benchmark half-life.** Contamination builds up as a benchmark ages and gets copied around. So
a benchmark's usefulness decays on a schedule set by how famous it is. You could estimate that
schedule from how fast it spreads across the web. Treating it with numbers, as an expiry date
rather than a question of reputation, would be an improvement.

**The reliability gap as a measured quantity.** The distance between benchmark score and real
performance in production is the number practitioners actually need. Nobody publishes it.
Measuring it systematically across families of tasks is the most useful open project for
experiments in {{part:16}}. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:rsn-vs-generation}} opened {{part:16}} with an argument. It said that accuracy on held-out
data cannot tell computing an answer apart from fitting one. It proposed paraphrase consistency
as the test. This chapter applies that test to the benchmark itself, and
{{eq:form-variance-share}} is its version in numbers.

{{ch:rsn-cot}}, {{ch:rsn-test-time-compute}}, {{ch:rsn-self-consistency}},
{{ch:rsn-supervision}} and {{ch:rsn-tool-assisted}} all rest on measured comparisons. This
chapter tells you how many renderings those comparisons needed to be trustworthy. Read the
effect sizes in this part with {{eq:ranking-stability}} in mind. The large ones survive it
easily: a $128\times$ budget moving *coverage* (the share of problems solved at least once)
$9.6\% \to 100\%$, or a per-step tool losing at every length. Small effects do not survive it.

{{ch:rsn-tool-assisted}}'s specification-versus-correctness distinction has the same shape as
benchmark-versus-capability. And {{ch:rsn-supervision}}'s lucky-chain rate has the same shape as
contamination. In each case you get a correct-looking result without the skill it is supposed to
prove.

## 17. Exercises

1. In the first listing, set the true gap to $0.3$ points. Find how many renderings you need
   for a $95\%$ correct ranking. Compare your answer with the quadratic prediction from
   {{eq:ranking-stability}}.

2. Make the renderings correlated: draw `form_effect` from a distribution with a shared
   component. Show that the effective number of independent renderings is smaller than $k$.

3. Add a third model with high ability and high form sensitivity. Construct a rendering on
   which it beats both of the others. How hard is that rendering to find?

4. In the second listing, let memorisation partly carry over to the reworded copy. Measure how
   quickly the reworded score stops estimating true ability.

5. Implement the item-response residual diagnostic from {{sec:15-advanced-concepts}}. Test
   whether it separates the contaminated model from the form-fitted one, where the overall gap
   cannot.

6. Take a public benchmark. Generate ten renderings of part of it by swapping names and
   numbers. Measure the form share for two models you can access.

## 18. Interview Questions

1. One model scores 72 and another 70 on the same benchmark. What can you conclude?

2. Why does running more trials per item not reduce the uncertainty in a benchmark comparison?

3. How would you measure contamination without access to anyone's training data?

4. Your reworded benchmark shows a 10-point drop. Name two very different causes, and say how
   you would tell them apart.

5. Why does contamination squeeze the top of a leaderboard rather than the bottom?

6. You are asked to certify that a model is better than a competitor's. What experiment do you
   run, and what do you report?

## 19. Research Questions

1. Can you describe the range of wordings that a benchmark quietly defines? How far is it from
   the range of real user phrasings?

2. Is there a statistic that identifies contamination separately from form-fitting, without
   access to training data? {{eq:gap-is-not-identifiable}} rules out the overall gap. Structure
   at the level of single items may not be ruled out.

3. How large is the reliability gap in practice, for each family of tasks, and what predicts it?

4. Does optimising against a benchmark measurably raise a model's form share over successive
   releases? And would that make form share an early warning that a benchmark is used up?

5. Can you keep benchmark difficulty the same under rewording in a way you can verify up front,
   rather than checking it afterwards against a trusted model?

## 20. Chapter Summary

A benchmark score is a draw from a distribution over renderings ({{eq:score-is-a-draw}}). The
width of that distribution is not published. Two models whose true abilities differ by $1.2$
points produced a measured gap with a standard deviation of $1.4$. The worse model won on
$21.5\%$ of renderings. Averaging eight renderings raised ranking accuracy from $78.8\%$ to
$99.2\%$. The cost was just swapping names and numbers.

More trials per item do not help. Score variance splits into a sampling term that falls as
$1/NT$ and a rendering term that does not fall ({{eq:variance-decomposition}}). For a
form-sensitive model the rendering term was $96.7\%$ of the total. **A confidence interval from
item-level sampling is a precise interval on the wrong quantity.** The upside is the spread
across renderings. It is free once you have them. It directly estimates how much the surface
form enters the computation. And it differed by a factor of two and a half between two models of
nearly equal ability.

On contamination, the useful result is that you do not need to detect it. Familiarity detectors
lose precision, from $100\%$ to $38\%$, exactly as benchmark text starts to look like training
text. That is the realistic situation. But a reworded copy estimates true ability at every
contamination level from $0\%$ to $50\%$. So scoring one avoids the problem entirely.

And the result that closes {{part:16}}: a clean model with a form-specific edge produced a
$+9.6$ point gap between original and reworded scores. A model that memorised a quarter of the
test set produced $+9.5$. The gap does not identify the cause ({{eq:gap-is-not-identifiable}}).
It measures how much of the score depends on the published wording. Memorisation and
overfitting to phrasing are two roads to the same place.

That is acceptable, because both are scores that will not hold up on your traffic. This brings
{{part:16}} back to where it began. Do not ask whether the model scored well. Ask what it scores
on a version of the question that did not exist when it was trained.

## 21. Further Reading

{{cite:mirzadeh2024gsmsymbolic}} is the paper this chapter is built on. The part worth reading
closely is the template machinery, not the headline result. The machinery is the part you can
reuse.

{{cite:sprague2024tocot}} is a model of careful benchmark aggregation (combining results from
many tests). It is a *meta-analysis* (a study of studies) over a hundred papers. On top of that
it runs its own evaluations across twenty datasets and fourteen models. That is what it takes to
make a solid claim about where a technique helps.

{{cite:cobbe2021gsm8k}} and {{cite:lightman2023verify}} are the benchmarks on which most of
{{part:16}}'s results are measured. Read them with this chapter's rendering-variance question in
mind.

{{cite:brown2024monkeys}} and {{cite:snell2024testtime}} report effect sizes large enough to
survive everything in this chapter. That is worth noticing. The results {{part:16}} leans on
hardest are the ones with the most room above the noise.
