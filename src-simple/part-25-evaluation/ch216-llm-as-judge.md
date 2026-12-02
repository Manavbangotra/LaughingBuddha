---
id: ev-llm-judge
number: 216
part: XXV
tier: full
status: draft
requires: [agreement-caps-measurable-quality, guideline-defect-is-the-cheapest-disagreement,
           a-score-needs-a-human-baseline, reference-scoring-penalises-valid-answers]
provides: [judge-agreement-is-at-the-human-ceiling, position-advantage-decides-close-pairs,
           self-preference-distorts-the-ranking, optimising-against-a-judge-diverges]
citations: [zheng2023judge, wang2023unfair, rein2023gpqa, card2020power]
---

## 1. Learning Objectives

An *LLM judge* is a large language model that you ask to grade or compare the outputs of other
models. By the end of this chapter you will be able to:

- Read a judge–human agreement figure the right way. You compare it with the human–human
  ceiling (how often two people agree with each other), not with 100%.
- Express three biases (position, verbosity and self-preference) in quality-equivalent units.
  That means: how much real quality a bias is "worth". Then you can work out which comparisons
  each bias decides.
- Design a both-orders protocol, where the judge sees each pair in both orders. You will also
  explain why its real value is in the verdicts it refuses to give.
- Show that a selection loop run against a judge drifts away from true quality, and that it
  drifts at a predictable rate.
- Compute the human spot-check rate you need to detect a drift of a given size.

## 2. Why This Matters

{{cite:zheng2023judge}} reported that strong LLM judges reach **over 80% agreement** with
human preferences. Most people read that as "the judge is 80% right." But look at people
first. Two humans agree at **81%** on the same kind of comparison. So the correct reading is
**the judge performs like another annotator** ({{eq:judge-agreement-is-at-the-human-ceiling}}).
An *annotator* is a person who labels or grades examples. This is a claim about
*concordance* (how often two graders agree), not about truth. And the ceiling from
{{ch:ev-why-hard}} says this way of checking the judge cannot show anything better than that.
In plain words: if two teachers marking the same essays agree 81% of the time, a third marker
who agrees with them 80% of the time is doing as well as a teacher. It does not mean the third
marker is wrong one time in five.

The same paper's abstract also lists three biases: position, verbosity and self-enhancement.
{{cite:wang2023unfair}} measured the first one. **Swapping the order of two candidates made a
weaker model beat a stronger one on 66 of 80 queries.** Now put the bias in quality-equivalent
units. Suppose being shown first is worth 0.06 on a quality scale. Then **45%** of candidate
pairs are closer together than that bias. And **24%** of verdicts flip when you swap the order
({{eq:position-advantage-decides-close-pairs}}). In plain words: for nearly half of all pairs,
the order you show them in matters more than which answer is better.

There is a fix. You judge both orders and keep only the verdicts that survive the swap. That
takes accuracy from **74.6% to 88.7%**. But the real value is something else. The protocol
**declines to decide 36%** of pairs. Those are the pairs where the judge never had a real
answer.

Self-preference is worse, because of how it is built. It closes the loop: the judge favours
the very kind of model it is helping to choose. Suppose a judge favours its own model family by
**0.055**. That is enough to overturn a ranking whose true top-two gap is **0.013**
({{eq:self-preference-distorts-the-ranking}}). A *model family* means models from the same
maker and lineage, which share training data and style. Only *family diversity* in an ensemble
removes this bias. An *ensemble* is a group of judges whose votes you combine. Taking more
samples from the same model does nothing.

Finally, any selection loop run against a judge *diverges*: the judge's score and real quality
pull apart. Suppose you run six rounds, and each round you pick the best of eight variants. The
judge's score goes up **0.1094**. True quality goes up **0.0219**. So only **20% of the
reported gain is real** ({{eq:optimising-against-a-judge-diverges}}). And the real share falls
every round. In plain words: the scoreboard says you improved five times as much as you did.

## 3. Prerequisites

This chapter leans on four results from earlier chapters.

{{eq:agreement-caps-measurable-quality}} from {{ch:ev-why-hard}} is what lets you make sense of
the 80% figure. The human labels you check against are noisy, so agreement with them has an
upper limit. A judge checked this way can reach the human level, and no further.

{{eq:guideline-defect-is-the-cheapest-disagreement}} from {{ch:ev-human}} carries straight over.
A judge prompt *is* an annotation guideline: the written instructions you give a grader. It
leaves things unclear in the same places, for the same reasons. So rewriting the prompt is the
judge's cheapest improvement too, just as rewriting the guideline was for people.

{{eq:a-score-needs-a-human-baseline}} from {{ch:ev-llm-benchmarks}} explains why the
human–human number belongs beside the judge–human number in every report. Without it, the judge
number has nothing to be compared with.

{{eq:reference-scoring-penalises-valid-answers}} from {{ch:ev-why-hard}} explains why judges
exist at all. For open-ended tasks, a *reference* answer is only one of many acceptable answers.
Scoring against it marks the others wrong. A judge instead checks against a boundary it has
learned: a sense of what counts as good.

{{cite:card2020power}} supplies the method for sizing the spot-check in
{{sec:9-practical-example}}.

## 4. Intuitive Explanation

The case for an LLM judge is simple, and mostly correct. You cannot score open-ended outputs by
comparing them with one reference answer. {{ch:ev-why-hard}} showed that a single-reference
metric marks 99% of correct summaries wrong. Humans can judge these outputs, but humans are slow
and expensive. A model can judge them for a fraction of a cent each. So you use a model.

The real question is what you have bought. The answer starts with reading the headline number
correctly.

{{cite:zheng2023judge}} reports over 80% agreement between strong judges and human
preferences. Your instinct is to read that as an accuracy. The judge is right four times in
five and wrong one time in five. So there seems to be a 20% gap to close by building better
judges.

Now put the human–human number next to it. Ask two annotators to compare the same pair of
outputs. They agree about 81% of the time. That is not because they are careless. It is
because many pairs are genuinely close. For a genuinely close pair, there is no single right
answer that both annotators could reach. It is like two friends rating two pizzas that are
almost the same: they will sometimes disagree, and neither is wrong.

So the judge agrees with a human about as often as one human agrees with another. **There is no
20% gap to close.** The judge has reached the highest level that this way of checking can
measure. Any further "improvement" will show up as noise. Worse, it may look like a step
backwards, measured against labels that were the limiting factor all along.

That is the first and most useful correction, and it changes what you do next. If the judge is
at the human level, stop trying to make it agree more. Start asking what *systematic* errors it
makes that a human would not. A systematic error is one that always leans the same way. These
errors do not show up in an agreement number at all.

There are three, and {{cite:zheng2023judge}} names them: position, verbosity, and
self-enhancement.

**Position** bias is the easiest to measure and the most embarrassing. You show the judge two
candidates, and it prefers the first one, whatever they say.
{{cite:wang2023unfair}} showed this clearly. They took 80 queries where ChatGPT judged ChatGPT's
answer better than Vicuna-13B's. Then they swapped the order the answers were shown in. They got
the opposite verdict on 66 of them. In plain words: the same judge, looking at the same two
answers, changed its mind most of the time just because the order changed.

The useful way to think about this is in quality-equivalent units. Suppose quality runs on a
scale from 0 to 1, and being shown first is worth 0.06 on that scale. Then any pair whose true
quality differs by less than 0.06 is decided by the order, not by the content. On a realistic
spread of candidate pairs, that covers 45% of them. And 24% of all verdicts flip when you swap
the order. That is roughly one verdict in four.

The fix is obvious once you say it: judge both orders. What is less obvious is where the value
comes from. Suppose you run both orders and keep only the verdicts that survive the swap. Then
accuracy on the pairs you decide goes from 74.6% to 88.7%. But you decide only 64% of pairs. You
*refuse* to judge the other 36%.

That refusal is the point. The refused pairs are the ones where the position advantage is bigger
than the quality difference. In other words, they are the pairs where the judge has no real
information. A single-order run answers them anyway, confidently, and barely better than chance.
Suppose you break those ties by tossing a coin. Then overall accuracy is 78.2%, barely above
single-order. **The gain is not in the extra judgement. It is in knowing which verdicts to
throw away.** Think of a referee who admits "I didn't see it" instead of guessing: the honest
"don't know" is worth more than a confident guess.

**Verbosity** bias has the same shape, with a nastier result. *Verbosity* means wordiness:
longer output gets a bonus from the judge. In the model used here, doubling the length is worth
0.085 in quality-equivalent units. That is enough to win 74% of genuine ties. It is also enough
to overturn a 0.10 quality deficit 46% of the time. In plain words: a longer answer that is
clearly worse still wins almost half the time.

The real damage is not the single wrong verdict. It is what happens when you use the judge in a
loop. Suppose each round you pick the best of eight variants, and you run five rounds. Output
length grows to 2.29× the starting length, more than double. The judge's score rises from 0.640
to 0.762. True quality rises only from 0.640 to 0.660. So most of the reported gain is just
length.

Nothing in that loop looks wrong from the inside. Each round really does improve the judge's
score. Each variant really is chosen on merit, as the judge sees merit. Nobody is cheating.

**Self-enhancement** is the third bias, and it is built differently from the other two.
Position and verbosity are biases toward a *property* of an answer: where it sits, how long it
is. Self-preference is a bias toward a *source*: who wrote it. Suppose the favoured source is
the model family you are building. Then the evaluation is no longer outside the system it is
judging. It is like letting a student mark their own exam.

The bias does not need to be big to matter. In the example here, a judge from family A adds
0.055 to every family-A candidate. That pushes the genuinely best model out of first place. Why?
Because the true gap between the top two candidates is only 0.013. And 0.013 is not an unusually
tight race. It is what a race looks like when a team has already narrowed its choice down to a
shortlist of strong models. In plain words: the self-bonus is about four times bigger than the
real gap, so it decides the winner.

The remedy is an ensemble of judges, with one important detail. Two judges from the same family
leave the bias exactly where one judge left it. Two judges from different families cut it in
half. **Family diversity removes the bias; judge count does not.** This matters because people
very often build an "ensemble of judges" by taking several samples from the same model. That
reduces *variance* (random wobble between runs). It does nothing about *bias* (a steady lean in
one direction).

That brings the chapter to the failure that no protocol can fix.

Any selection loop run against a judge pushes toward the judge's *decision boundary*: the line
it draws between "better" and "worse". That boundary is linked to quality. That is why the judge
agrees with humans 81% of the time. But it is not the same as quality. Picking the best of eight
variants each round moves both things forward: true quality and the feature the judge likes. And
it moves the feature faster whenever the feature varies more among the candidates than quality
does. It usually does. Wordiness, formatting, confident wording and structural markers (like
headings and bullet points) all vary more across candidate variants than real correctness does.

After six rounds, the judge reports an improvement of 0.109. The real improvement is 0.022.
Twenty percent of the reported gain is real, and that share keeps falling.

This is *selection on a noisy proxy*, a well-known failure. A *proxy* is something you measure
because you cannot measure the real target directly. What makes it hard here is that the proxy
looks like a measurement. At no point in the loop is anyone gaming anything.

The only tool that sees the drift is a human spot-check: a person grades a sample of the outputs.
Its cost depends on how small a drift you refuse to miss. To detect a drift of 0.06, you need
977 human-rated items. That is 24% of a 4,000-item round. To detect 0.02, you need the whole
set. At that point the judge has saved you nothing at that level of detail.

That is the honest summary of what a judge is for. **It turns an evaluation you could not
afford into one you can, at the cost of a blind spot whose size you must measure separately.**
The spot-check is that measurement. Its cost is a dial you set. If you set it to zero, the judge
stops being a measuring tool and becomes a guess you never test.

## 5. Formal Explanation

**Agreement and its ceiling.** Let $a_{hh}$ be human–human agreement and $a_{jh}$
judge–human agreement on the same set of pairs. Both are measured against the same noisy
reference: human labels. So $a_{jh} \le a_{hh} + \epsilon$, where the small extra term allows
for chance. Equality holds when the judge's errors are independent of the human's errors and
about as frequent. So when you see $a_{jh} \approx a_{hh}$, it tells you "the judge is at
annotator level". It does not tell you "the judge is $a_{jh}$ accurate". To claim that, you
would need a reference with no errors at all.

**Biases as quality-equivalent offsets.** Here is a simple model of the judge's decision. It
chooses the first candidate when $\Delta q + \beta + \varepsilon > 0$. Here $\Delta q$ is the
true quality difference, $\beta$ is the sum of presentation offsets (position, length), and
the noise is $\varepsilon
\sim \mathcal{N}(0, \sigma^2)$, a random bell-curve wobble. In words: the judge picks the first
candidate when the real difference, plus the bias, plus some random noise, comes out positive.
Then $\Pr[\text{correct}] = \Phi((\Delta q + \beta)/\sigma)$ when the better candidate carries
the offset, and $\Phi((\Delta q - \beta)/\sigma)$ when it does not. (The Phi function is the
running total of the standard bell curve. It turns a distance into a probability.) So the
swap-flip rate is the gap between those two. It is largest at $\Delta q = 0$, when the two
candidates are equally good. It shrinks as $|\Delta q|$ grows past $\beta$, that is, once the
real difference is bigger than the bias.

**Both-orders protocol.** You run both orders. The two runs agree with probability $p_A p_B +
(1-p_A)(1-p_B)$, where $p_A, p_B$ are the chances of being correct under each order. In words:
either both runs are right, or both are wrong. Given that they agree, the chance they are right
is $p_A p_B / [p_A p_B + (1-p_A)(1-p_B)]$. This is bigger than $\tfrac12(p_A + p_B)$ (the plain
average) whenever $p_A, p_B > \tfrac12$, that is, whenever each order is better than a coin
toss. So the protocol works by *conditioning*, not by *averaging*. It keeps only the cases
where the two runs agree. That is why breaking the ties destroys most of the gain: you put back
the very cases you were filtering out.

**Ensembles.** Suppose your judges come from families $\{f_1, \dots, f_m\}$. Each judge adds a
self-bonus $\beta_s$ when the candidate's family matches its own. Then the average bonus for a
candidate of family $g$ is $\beta_s \cdot |\{i : f_i = g\}| / m$. In words: the bonus times the
share of judges from that candidate's family. What matters is how much this bonus differs
between candidates. That difference is zero when every candidate family has an equal share of
judges. Copying one judge several times does not change it at all.

**Selection divergence.** Suppose candidate variants have true quality $\sim
\mathcal{N}(\mu_q, \sigma_q^2)$ and a judge-favoured feature $\sim \mathcal{N}(\mu_b,
\sigma_b^2)$. The two are independent, and the judge's score is their sum. Now pick the best of
$N$ by judge score. Each component moves forward in proportion to its variance (how spread out
it is). Each round adds about
$k_N \sigma_q^2 / \sqrt{\sigma_q^2 + \sigma_b^2}$ to true quality and
$k_N \sigma_b^2 / \sqrt{\cdot}$ to the bias, where $k_N \approx \sqrt{2 \ln N}$ grows slowly
with the number of candidates. So the share of the reported gain that is real is
$\sigma_q^2 / (\sigma_q^2 + \sigma_b^2)$. That share is the same every round, and it does not
depend on $N$. In plain words: if the judge-favoured feature is four times as spread out as
quality, only one part in five of each round's gain is real.

## 6. Mathematical Foundation

Here is the agreement figure, read against the right reference:

$$a_{jh} \approx a_{hh} \;\Longrightarrow\; \text{judge} \equiv \text{annotator}, \qquad r_{\max} = \sqrt{\kappa(a_{hh})}$$ (eq:judge-agreement-is-at-the-human-ceiling)

At $a_{hh} = a_{jh} = 0.81$: $\kappa = 0.62$, and the judge is at the ceiling, not 19% below
perfect. (Kappa is an agreement score that removes the agreement you would get by chance.)

Here is presentation bias in quality-equivalent units:

$$\Pr[\text{flip on swap}] = \Phi\!\left(\frac{\Delta q + \beta}{\sigma}\right) - \Phi\!\left(\frac{\Delta q - \beta}{\sigma}\right), \qquad \Pr[|\Delta q| < \beta] = 45\%$$ (eq:position-advantage-decides-close-pairs)

At $\beta = 0.06$, $\sigma = 0.13$: the overall flip rate is 24%. The both-orders protocol
decides 64% of pairs, at 88.7% accuracy on those.

Here is self-preference against the margin it has to beat:

$$\text{ranking preserved} \iff \beta_s < \Delta q_{(1),(2)}, \qquad \beta_s^{\text{ens}} = \beta_s \frac{|\{i : f_i = g\}|}{m}$$ (eq:self-preference-distorts-the-ranking)

At $\beta_s = 0.055$ against a top-two gap of $0.013$, the ranking is turned upside down.
Ensembles shrink $\beta_s^{\text{ens}}$ only through family diversity, never through more copies
of the same judge.

And here is the divergence of a selection loop:

$$\frac{\Delta q_{\text{true}}}{\Delta q_{\text{judged}}} = \frac{\sigma_q^2}{\sigma_q^2 + \sigma_b^2} = 20\%$$ (eq:optimising-against-a-judge-diverges)

This does not depend on the number of variants. More candidates per round speeds up both terms
equally, so the ratio does not improve.

## 7. Internal Mechanics

Why does position bias exist at all? The judge reads the two candidates one after the other.
The first one sets the frame, and the judge then measures the second one against it. That is
not a strange quirk of transformers. It is the same *anchoring* effect (the first thing you see
pulls your judgement toward it) that {{ch:ev-human}}'s presentation table measured in humans,
and at a similar size. The mechanism is shared with people. So you should expect it to last
across model generations, rather than vanish when training gets better.

Verbosity bias has a more specific cause. It is worth naming, because it suggests a partial fix.
A longer answer has more chances to satisfy any test the judge is checking. Suppose the prompt
asks whether the answer is complete, thorough and well-supported. A longer answer is more likely
to *visibly* meet all three. "Visibly" is the key word. The judge scores what it can see, not
what is true. You can tie the judge to a *rubric* (a fixed list of criteria) and tell it
plainly that length does not count. That reduces the bias by a measurable amount. It does not
remove it. The underlying effect comes from how much evidence the answer packs in, not from what
the instructions say. It is like a teacher told to ignore essay length who still finds the long
essay more convincing because it simply contains more points.

Self-preference is the least understood of the three. There are two likely causes. First, a
model gives higher *likelihood* (it finds text more probable) to text that resembles what it
would write itself. Second, models in one family share style habits, and a judge from that
family reads those habits as signs of quality. Both causes predict that the effect grows with
how distinctive a family's style is. So it should be *larger* for models with a strong house
style, and smaller for models trained on similar data. You can measure it directly. Score one
fixed set of candidates with judges from several families, and look at how far apart their
scores are.

The loop divergence has an important property that the model makes clear and intuition gets
wrong. The share of the reported gain that is real is
$\sigma_q^2/(\sigma_q^2 + \sigma_b^2)$. That is a ratio of *variances* among the candidates. It
is not the correlation between the judge and quality. So a judge that agrees with humans 81% of
the time can still drive a loop where 80% of the reported gain is bias. All it takes is for the
bias-carrying features to vary more across the generated candidates than quality does. **The
agreement statistic does not limit the divergence.** Teams that check a judge once and then run
it in a loop have measured one quantity. A different quantity controls how the loop behaves.

Notice also what does *not* help: more variants per round. A larger $N$ makes $k_N$ bigger.
That speeds up both components equally and leaves the ratio the same. Searching harder against a
biased target just finds more bias, faster. It is like searching a bigger pile of exam answers
for the longest one: you will find a longer one, not a more correct one.

## 8. Implementation

The first listing reads the agreement figure and puts a price on the presentation biases.

```python {tier=A name=judge-agreement-is-at-the-human-ceiling}
"""A judge agreeing with humans 80% of the time has matched the humans, not the truth.

cite:zheng2023judge reported that strong LLM judges reach over 80% agreement with human
preferences, which is usually read as "the judge is 80% right". It is not that. Two humans
agree at about the same rate, so the judge has reached the level of another annotator, and
ch:ev-why-hard's ceiling says no instrument validated this way can do better
(eq:judge-agreement-is-at-the-human-ceiling).

The same abstract lists position, verbosity and self-enhancement biases, and
cite:wang2023unfair measured the first: swapping the order of two candidates made a weaker
model beat a stronger one on 66 of 80 queries.

This listing computes what an order advantage is worth in quality-equivalent units, and
therefore which comparisons are decided by presentation rather than by content
(eq:position-advantage-decides-close-pairs).
"""
import math

HUMAN_HUMAN = 0.81            # two annotators on the same pair, from ch:ev-human
JUDGE_HUMAN = 0.81            # cite:zheng2023judge, "over 80%"
JUDGE_SELF = 0.88             # same judge, same pair, resampled
CHANCE = 0.50


def kappa(obs):
    return (obs - CHANCE) / (1.0 - CHANCE)


print("What an agreement rate actually says, once there is something to")
print("compare it against.")
print()
print(f"{'comparison':>28}{'agreement':>12}{'kappa':>9}"
      f"{'implied error':>16}{'reading':>26}")
print("-" * 91)
ROWS = [
    ("two humans",              HUMAN_HUMAN, "the ceiling"),
    ("judge vs human",          JUDGE_HUMAN, "at the ceiling"),
    ("judge vs itself",         JUDGE_SELF,  "more self-consistent"),
    ("coin flip",               CHANCE,      "the floor"),
]
agree = {}
for name, a, reading in ROWS:
    e = (1.0 - math.sqrt(max(0.0, 2.0 * a - 1.0))) / 2.0
    agree[name] = (a, kappa(a), e)
    print(f"{name:>28}{a:>12.0%}{kappa(a):>9.2f}{e:>16.3f}{reading:>26}")

print()
print("The judge is not 80% right. It is as close to a human as another")
print("human is, which is the strongest claim this design can support.")

print()
print()
print("Position advantage, in quality-equivalent units.")
print()
POS_ADV = 0.06                # first-shown candidate's bonus, on a 0-1 quality scale
NOISE = 0.13                  # judge decision noise, same units
GAPS = [0.02, 0.05, 0.10, 0.16, 0.25, 0.40]


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def p_pick_better(gap, first_is_better):
    """P(judge picks the genuinely better candidate)."""
    adv = POS_ADV if first_is_better else -POS_ADV
    return phi((gap + adv) / NOISE)


print(f"{'true quality gap':>18}{'better shown first':>21}"
      f"{'better shown second':>22}{'flips on swap':>16}")
print("-" * 77)
flip = {}
for g in GAPS:
    a = p_pick_better(g, True)
    b = p_pick_better(g, False)
    flip[g] = (a, b, a - b)
    print(f"{g:>18.2f}{a:>21.1%}{b:>22.1%}{a - b:>16.1%}")

print()
print(f"a candidate shown first carries a {POS_ADV:.2f} quality-equivalent bonus,")
print("so any pair closer than that is decided by the order")

print()
print()
print("How much of a real comparison set that covers.")
print()
# Realistic distribution of true quality gaps between two candidate models.
GAP_DIST = [(0.02, 0.24), (0.05, 0.21), (0.10, 0.19),
            (0.16, 0.14), (0.25, 0.13), (0.40, 0.09)]
print(f"{'true gap':>10}{'share of pairs':>17}{'decided by order?':>20}"
      f"{'flip rate':>12}{'weighted':>11}")
print("-" * 70)
tot_flip = 0.0
below = 0.0
for g, sh in GAP_DIST:
    f = flip[g][2]
    tot_flip += sh * f
    if g < POS_ADV:
        below += sh
    print(f"{g:>10.2f}{sh:>17.0%}{('yes' if g < POS_ADV else 'no'):>20}"
          f"{f:>12.1%}{sh * f:>11.3f}")
print("-" * 70)
print(f"{'TOTAL':>10}{1.0:>17.0%}{'':>20}{'':>12}{tot_flip:>11.3f}")
print()
print(f"{below:.0%} of pairs are closer than the position advantage;")
print(f"{tot_flip:.0%} of verdicts change when the order is swapped")

print()
print()
print("The fix, and what it costs: judge both orders and keep only the")
print("verdicts that survive.")
print()
print(f"{'protocol':>28}{'judgements':>13}{'decided':>11}"
      f"{'undecided':>12}{'accuracy on decided':>22}")
print("-" * 86)
ACC_SINGLE = sum(sh * (0.5 * (flip[g][0] + flip[g][1])) for g, sh in GAP_DIST)
# Both orders: decided when the two runs agree.
dec, corr = 0.0, 0.0
for g, sh in GAP_DIST:
    a, b = flip[g][0], flip[g][1]
    both_right = a * b
    both_wrong = (1 - a) * (1 - b)
    dec += sh * (both_right + both_wrong)
    corr += sh * both_right
print(f"{'single order':>28}{1:>13}{1.0:>11.0%}{0.0:>12.0%}"
      f"{ACC_SINGLE:>22.1%}")
print(f"{'both orders, agree required':>28}{2:>13}{dec:>11.0%}"
      f"{1 - dec:>12.0%}{corr / dec:>22.1%}")
print(f"{'both orders, tie broken by coin':>28}{2:>13}{1.0:>11.0%}"
      f"{0.0:>12.0%}{(corr + 0.5 * (dec - corr) + 0.5 * (1 - dec)):>22.1%}")

print()
print(f"balancing order raises accuracy on decided pairs from "
      f"{ACC_SINGLE:.1%} to {corr / dec:.1%}")
print(f"and honestly refuses to decide {1 - dec:.0%} of them")

print()
print()
print("Verbosity, the second bias, priced the same way.")
print()
LEN_ADV_PER_50PCT = 0.05      # quality-equivalent bonus per 50% more output
print(f"{'length vs baseline':>20}{'quality-equiv bonus':>22}"
      f"{'win rate at gap 0':>20}{'wins a 0.10 deficit?':>23}")
print("-" * 85)
verb = {}
for mult in (1.0, 1.25, 1.5, 2.0, 3.0):
    bonus = LEN_ADV_PER_50PCT * math.log(mult) / math.log(1.5)
    w0 = phi(bonus / NOISE)
    beats = phi((bonus - 0.10) / NOISE)
    verb[mult] = (bonus, w0, beats)
    print(f"{mult:>19.2f}x{bonus:>22.3f}{w0:>20.1%}{beats:>23.1%}")

print()
print()
print("And what that does over rounds of selecting variants against the judge.")
print()
print(f"{'round':>7}{'length mult':>14}{'judge score':>14}"
      f"{'true quality':>15}{'divergence':>13}")
print("-" * 63)
length = 1.0
true_q = 0.640
drift = {}
for r in range(0, 6):
    bonus = LEN_ADV_PER_50PCT * math.log(length) / math.log(1.5)
    judged = true_q + bonus
    drift[r] = (length, judged, true_q, judged - true_q)
    print(f"{r:>7}{length:>13.2f}x{judged:>14.3f}"
          f"{true_q:>15.3f}{judged - true_q:>13.3f}")
    length *= 1.18
    true_q += 0.004          # real progress, small
print(f"""
The agreement table is the correction most needed and it is the smallest table here. Two
humans agree {HUMAN_HUMAN:.0%} of the time on these pairs; the judge agrees with a human
{JUDGE_HUMAN:.0%} of the time (eq:judge-agreement-is-at-the-human-ceiling).

**Those are the same number**, and cite:zheng2023judge's result should be read as "the judge
performs like another annotator" rather than "the judge is right four times in five." The
second reading is a claim about truth; the data supports only a claim about concordance.

Notice also that the judge is *more consistent with itself* ({JUDGE_SELF:.0%}) than it is
with a human. That gap is where the biases live: a systematic preference is perfectly
self-consistent and reduces agreement with people who do not share it.

The position table converts cite:wang2023unfair's finding into something you can plan with.
An order advantage of {POS_ADV:.2f} on a quality scale means the judge picks the genuinely
better candidate {flip[0.05][0]:.0%} of the time when the better one is shown first, and
{flip[0.05][1]:.0%} of the time when it is shown second, on a pair whose true gap is
{0.05:.2f}.

**That is a {flip[0.05][2]:.0%} swing produced by the order of two items in a prompt**, on
a comparison that has nothing to do with order.

The coverage table says how much of a real comparison set that governs.
{below:.0%} of candidate pairs differ by less than the position advantage, and
{tot_flip:.0%} of all verdicts flip when the order is swapped. cite:wang2023unfair reported
66 of 80 queries flippable, which is a stronger result on a set chosen to demonstrate the
effect; the arithmetic here says a garden-variety comparison set is around
{tot_flip:.0%} exposed.

The protocol table is the fix and it is cheap. Judging both orders and keeping only verdicts
that survive the swap takes accuracy on decided pairs from {ACC_SINGLE:.1%} to
{corr / dec:.1%}, at exactly twice the judging cost.

The important column is the fourth one. **The protocol declines to decide
{1 - dec:.0%} of pairs**, and that refusal is the feature rather than the cost. Those are
the pairs where the position advantage exceeds the quality difference, which is to say the
pairs where the judge has no information -- and a single-order run answers them anyway,
confidently, at slightly better than chance.

The last row shows what happens if you break the ties with a coin: overall accuracy
{(corr + 0.5 * (dec - corr) + 0.5 * (1 - dec)):.1%}, barely above the single-order number.
**The gain is not in the extra judgement, it is in knowing which verdicts to discard.**

The verbosity table prices the second listed bias the same way. Output
{2.0:.1f} times longer carries a {verb[2.0][0]:.3f} quality-equivalent bonus, enough to win
{verb[2.0][1]:.0%} of ties and to overturn a {0.10:.2f} quality deficit
{verb[2.0][2]:.0%} of the time.

And the drift table is why that matters more than it looks. Selecting variants against this
judge for five rounds -- an entirely ordinary development loop -- takes output length to
{drift[5][0]:.2f} times baseline, the judge's score from {drift[0][1]:.3f} to
{drift[5][1]:.3f}, and true quality from {drift[0][2]:.3f} to {drift[5][2]:.3f}.

The measured improvement is {drift[5][1] - drift[0][1]:.3f} and the real one is
{drift[5][2] - drift[0][2]:.3f}. **Most of the reported gain is length.**

Nothing in that loop looks wrong from inside it. Each round genuinely improves the judge's
score, each variant is genuinely selected on merit as the judge sees merit, and the drift is
visible only against a measurement the loop does not contain. Which is
ch:ev-llm-judge's second listing.""")
```

## 9. Practical Example

Here is what an agreement rate tells you once you have something to compare it with:

```
                  comparison   agreement    kappa   implied error                   reading
-------------------------------------------------------------------------------------------
                  two humans         81%     0.62           0.106               the ceiling
              judge vs human         81%     0.62           0.106            at the ceiling
             judge vs itself         88%     0.76           0.064      more self-consistent
                   coin flip         50%     0.00           0.500                 the floor
```

**The judge is not 80% right. It is as close to a human as another human is**
({{eq:judge-agreement-is-at-the-human-ceiling}}). It is also *more consistent with itself* than
with a human. That is where the biases live. A steady preference is perfectly consistent with
itself, so self-consistency cannot reveal it.

```
  true quality gap   better shown first   better shown second   flips on swap
-----------------------------------------------------------------------------
              0.02                73.1%                 37.9%           35.2%
              0.05                80.1%                 46.9%           33.2%
              0.10                89.1%                 62.1%           27.0%
              0.25                99.1%                 92.8%            6.3%
              0.40               100.0%                 99.6%            0.4%
```

```
  true gap   share of pairs   decided by order?   flip rate   weighted
----------------------------------------------------------------------
      0.02              24%                 yes       35.2%      0.084
      0.05              21%                 yes       33.2%      0.070
      0.10              19%                  no       27.0%      0.051
      0.25              13%                  no        6.3%      0.008
----------------------------------------------------------------------
     TOTAL             100%                                      0.239
```

**45% of pairs are closer than the position advantage, and 24% of verdicts flip on a swap**
({{eq:position-advantage-decides-close-pairs}}). {{cite:wang2023unfair}}'s 66-of-80 is the same
effect, measured on a set chosen to show it off.

```
                    protocol   judgements    decided   undecided   accuracy on decided
--------------------------------------------------------------------------------------
                single order            1       100%          0%                 74.6%
 both orders, agree required            2        64%         36%                 88.7%
both orders, tie broken by coin            2       100%          0%                 78.2%
```

Judging both orders takes accuracy from **74.6% to 88.7%**, and it **refuses 36%** of pairs.
Break those ties with a coin and you get 78.2%. So **the gain is in knowing which verdicts to
throw away**, not in the extra judgement.

```
  length vs baseline   quality-equiv bonus   win rate at gap 0   wins a 0.10 deficit?
-------------------------------------------------------------------------------------
               1.50x                 0.050               65.0%                  35.0%
               2.00x                 0.085               74.5%                  45.6%
               3.00x                 0.135               85.1%                  60.8%

  round   length mult   judge score   true quality   divergence
---------------------------------------------------------------
      0         1.00x         0.640          0.640        0.000
      3         1.64x         0.713          0.652        0.061
      5         2.29x         0.762          0.660        0.102
```

Five rounds of selection give: length **2.29×**, judge score **+0.122**, true quality
**+0.020**. **Most of the reported gain is length**, and nothing in the loop looks wrong from
the inside.

The second listing takes on the bias that closes the loop.

```python {tier=A name=self-preference-distorts-the-ranking}
"""Self-preference is the bias that closes the loop, and a closed loop stops measuring.

cite:zheng2023judge lists self-enhancement alongside position and verbosity, and it is the
one with a different structure. Position and verbosity are biases toward a *property* of an
answer; self-enhancement is a bias toward a *source*, and when the source being favoured is
also the thing being developed, the evaluation stops being external to the system
(eq:self-preference-distorts-the-ranking).

Worse, any selection loop run against a judge optimises toward the judge's boundary rather
than toward quality, and the divergence is invisible from inside the loop
(eq:optimising-against-a-judge-diverges).

This listing measures the ranking distortion, prices judge ensembles, and computes the
human spot-check rate needed to notice the drift before it has been shipped.
"""
import math

SELF_BONUS = 0.055            # quality-equivalent bonus a judge gives its own family
NOISE = 0.13

CANDIDATES = [
    ("model from family A", 0.712, "A"),
    ("model from family B", 0.734, "B"),
    ("model from family C", 0.699, "C"),
    ("model from family A2", 0.721, "A"),
]


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


print(f"A judge from family A scores four candidates. Self-bonus "
      f"{SELF_BONUS:.3f}.")
print()
print(f"{'candidate':>22}{'true quality':>15}{'judged':>10}"
      f"{'true rank':>12}{'judged rank':>14}{'moved':>8}")
print("-" * 81)
judged = {n: q + (SELF_BONUS if f == "A" else 0.0) for n, q, f in CANDIDATES}
truth = {n: q for n, q, f in CANDIDATES}
tr = sorted(truth, key=lambda n: -truth[n])
jr = sorted(judged, key=lambda n: -judged[n])
for n, q, f in CANDIDATES:
    print(f"{n:>22}{q:>15.3f}{judged[n]:>10.3f}"
          f"{tr.index(n) + 1:>12}{jr.index(n) + 1:>14}"
          f"{tr.index(n) - jr.index(n):>8}")

print()
print(f"true winner: {tr[0]}")
print(f"judged winner: {jr[0]}")

print()
print()
print("How large the self-bonus has to be to flip the top of the ranking.")
print()
gap_top = truth[tr[0]] - max(truth[n] for n, q, f in CANDIDATES
                             if f == "A")
print(f"{'self-bonus':>12}{'judged winner':>24}{'correct?':>11}"
       f"{'margin':>10}")
print("-" * 57)
for b in (0.00, 0.01, 0.02, 0.03, 0.055, 0.10):
    j = {n: q + (b if f == "A" else 0.0) for n, q, f in CANDIDATES}
    w = max(j, key=lambda n: j[n])
    srt = sorted(j.values(), reverse=True)
    print(f"{b:>12.3f}{w:>24}{('yes' if w == tr[0] else 'no'):>11}"
          f"{srt[0] - srt[1]:>10.3f}")
print()
print(f"the true top-two gap is {gap_top:.3f}, so any self-bonus above that")
print("decides the comparison")

print()
print()
print("Judge ensembles: the bias averages out if the judges differ in family.")
print()
print(f"{'ensemble':>34}{'families':>11}{'residual bias':>16}"
       f"{'cost':>8}{'winner correct?':>18}")
print("-" * 87)
ENSEMBLES = [
    ("one judge, family A",              ["A"]),
    ("two judges, both family A",        ["A", "A"]),
    ("two judges, families A and B",     ["A", "B"]),
    ("three judges, A, B, C",            ["A", "B", "C"]),
    ("five judges, A, A, B, C, D",       ["A", "A", "B", "C", "D"]),
]
ens = {}
for name, fams in ENSEMBLES:
    sc = {}
    for n, q, f in CANDIDATES:
        bonus = sum(SELF_BONUS for jf in fams if jf == f) / len(fams)
        sc[n] = q + bonus
    resid = max(sc[n] - truth[n] for n in sc) - min(sc[n] - truth[n] for n in sc)
    w = max(sc, key=lambda n: sc[n])
    ens[name] = (len(set(fams)), resid, len(fams), w == tr[0])
    print(f"{name:>34}{len(set(fams)):>11}{resid:>16.4f}"
          f"{len(fams):>8}{('yes' if w == tr[0] else 'no'):>18}")

print()
print("Family diversity is what removes the bias, not judge count.")

print()
print()
print("The closed loop: selecting variants against the judge, round by round.")
print()
VARIANTS = 8
TRUE_SD = 0.004               # spread of true quality among candidate variants
BIAS_SD = 0.008               # spread of the judge-favoured feature among them
print(f"{'round':>7}{'judge score':>14}{'true quality':>15}"
      f"{'divergence':>13}{'share of gain that is real':>29}")
print("-" * 78)
true_q, judge_bias = 0.640, 0.0
loop = {}
for r in range(0, 7):
    js = true_q + judge_bias
    loop[r] = (js, true_q, js - true_q)
    real = (true_q - loop[0][1]) / max(js - loop[0][0], 1e-9) if r else 1.0
    print(f"{r:>7}{js:>14.4f}{true_q:>15.4f}{js - true_q:>13.4f}"
          f"{real:>29.0%}")
    # Selecting the best of VARIANTS on judge score advances both, but the
    # judge-favoured feature has more spread, so it advances more.
    k = math.sqrt(2.0 * math.log(VARIANTS))
    denom = math.sqrt(TRUE_SD ** 2 + BIAS_SD ** 2)
    true_q += k * TRUE_SD ** 2 / denom
    judge_bias += k * BIAS_SD ** 2 / denom

print()
print(f"after {6} rounds: judge says +{loop[6][0] - loop[0][0]:.4f}, "
      f"reality is +{loop[6][1] - loop[0][1]:.4f}")

print()
print()
print("Human spot-checks: how many judged items must be re-rated by a person")
print("to notice a divergence of a given size.")
print()
POWER_Z = 2.80
HUMAN_COST = 3.40
JUDGE_COST = 0.019
ITEMS_PER_ROUND = 4000
print(f"{'divergence to detect':>22}{'items to check':>17}{'share of set':>15}"
      f"{'cost/round':>13}{'vs full human':>16}")
print("-" * 83)
spot = {}
for d in (0.02, 0.04, 0.06, 0.10, 0.15):
    n = (POWER_Z ** 2) * 2.0 * 0.66 * 0.34 / (d ** 2)
    n = min(n, ITEMS_PER_ROUND)
    spot[d] = (n, n / ITEMS_PER_ROUND, n * HUMAN_COST)
    print(f"{d:>22.3f}{n:>17.0f}{n / ITEMS_PER_ROUND:>15.1%}"
          f"{n * HUMAN_COST:>13,.0f}"
          f"{n * HUMAN_COST / (ITEMS_PER_ROUND * HUMAN_COST):>15.1%}")

print()
print()
print("Putting a protocol together, priced per round.")
print()
print(f"{'protocol':>38}{'judge cost':>13}{'human cost':>13}"
      f"{'total':>10}{'drift it can see':>22}")
print("-" * 96)
def detectable(share):
    n = ITEMS_PER_ROUND * share
    if n < 1:
        return None
    return math.sqrt((POWER_Z ** 2) * 2.0 * 0.66 * 0.34 / n)


PROTOCOLS = [
    ("judge only, single order", 1, 0.0),
    ("judge, both orders", 2, 0.0),
    ("3-family ensemble, both orders", 6, 0.0),
    ("ensemble + 5% spot-check", 6, 0.05),
    ("ensemble + 20% spot-check", 6, 0.20),
    ("full human evaluation", 0, 1.00),
]
prot = {}
det = {}
for name, jc, hs in PROTOCOLS:
    j = ITEMS_PER_ROUND * jc * JUDGE_COST
    h = ITEMS_PER_ROUND * hs * HUMAN_COST
    d = detectable(hs)
    prot[name] = j + h
    det[name] = d
    catches = "no drift detection" if d is None else f"drift > {d:.3f}"
    print(f"{name:>38}{j:>13,.0f}{h:>13,.0f}{j + h:>10,.0f}{catches:>22}")

print()
print(f"full human evaluation is "
      f"{prot['full human evaluation'] / prot['ensemble + 5% spot-check']:.1f}x "
      f"the ensemble-plus-spot-check protocol")

print(f"""
The self-preference table is the smallest result and the most awkward one. The judge belongs
to family A, so it adds {SELF_BONUS:.3f} to both family-A candidates -- and that is enough to
move `{tr[0]}`, genuinely the best at {truth[tr[0]]:.3f}, out of first place
(eq:self-preference-distorts-the-ranking).

The true top-two gap is {gap_top:.3f} and the self-bonus is {SELF_BONUS:.3f}. **Any bias
larger than {gap_top:.3f} of a quality point decides the comparison**, because the candidates
a team is actually choosing between are close by construction -- nobody runs an evaluation
to distinguish a good model from a terrible one.

The threshold table makes that precise: the ranking is correct up to a bonus of
{gap_top:.3f} and wrong above it. That number is not a property of the judge, it is a
property of how close your candidates are, and **it gets smaller every year** as models
converge.

The ensemble table gives the fix and names the thing that matters. Two judges from the same
family leave the residual bias exactly where one did; two judges from different families cut
it in half; three families cut it further. **Diversity of family is what removes the bias,
and judge count on its own does nothing**, which matters because "use an ensemble of judges"
is usually implemented as several samples from the same model.

The loop table is the more serious problem, because there is no protocol fix for it inside
the loop. Selecting the best of {VARIANTS} variants each round against the judge advances
both true quality and the judge-favoured feature, and it advances the feature faster because
the feature has more spread among candidates -- {BIAS_SD:.3f} against {TRUE_SD:.3f}.

Six rounds later the judge reports an improvement of
{loop[6][0] - loop[0][0]:.4f} and the real improvement is
{loop[6][1] - loop[0][1]:.4f}. **{(loop[6][1] - loop[0][1]) / (loop[6][0] - loop[0][0]):.0%}
of the reported gain is real** (eq:optimising-against-a-judge-diverges), and the share falls
every round.

This is selection on a noisy proxy, which is a well-understood failure, arriving in a form
where the proxy looks like a measurement. Nothing inside the loop is wrong: each round
genuinely selects the variant the judge scores highest, and each round genuinely improves the
judge's score.

The spot-check table is the only instrument that sees it. Detecting a divergence of
{0.060:.3f} needs {spot[0.06][0]:.0f} human-rated items -- {spot[0.06][1]:.0%} of the round's
evaluation set -- at {spot[0.06][2]:,.0f} per round. Detecting {0.020:.3f} needs the whole
set, which is to say the judge has bought nothing at that resolution.

That is the honest statement of what a judge is for: **it converts an evaluation you could
not afford into one you can, at the cost of a blind spot whose size you must independently
measure.** The measurement is the spot-check, its cost is set by the divergence you are
willing to miss, and skipping it converts the judge from an instrument into a hypothesis.

The protocol table prices the whole arrangement. A three-family ensemble judged in both
orders with a {0.05:.0%} human spot-check costs
{prot['ensemble + 5% spot-check']:,.0f} a round against
{prot['full human evaluation']:,.0f} for full human evaluation --
{prot['full human evaluation'] / prot['ensemble + 5% spot-check']:.1f} times cheaper -- and
it catches position bias, self-preference, and any drift above
{det['ensemble + 5% spot-check']:.3f}.

Raising the spot-check to {0.20:.0%} costs
{prot['ensemble + 20% spot-check'] / prot['ensemble + 5% spot-check']:.1f} times as much and
takes the visible drift down to {det['ensemble + 20% spot-check']:.3f}. That is the dial worth arguing about, and it is the one that
is usually set to zero without a discussion.""")
```

```
             candidate   true quality    judged   true rank   judged rank   moved
---------------------------------------------------------------------------------
   model from family A          0.712     0.767           3             2       1
   model from family B          0.734     0.734           1             3      -2
   model from family C          0.699     0.699           4             4       0
  model from family A2          0.721     0.776           2             1       1
```

A **0.055** self-bonus moves the genuinely best model from first place to third
({{eq:self-preference-distorts-the-ranking}}). That happens because the true top-two gap is
only **0.013**, which is what a shortlist looks like.

```
                          ensemble   families   residual bias    cost   winner correct?
---------------------------------------------------------------------------------------
               one judge, family A          1          0.0550       1                no
         two judges, both family A          1          0.0550       2                no
      two judges, families A and B          2          0.0275       2               yes
             three judges, A, B, C          3          0.0000       3               yes
        five judges, A, A, B, C, D          4          0.0110       5               yes
```

**Family diversity removes the bias; judge count does nothing.** And people usually build an
"ensemble of judges" from several samples of one model, which is exactly the version that does
nothing.

```
  round   judge score   true quality   divergence   share of gain that is real
------------------------------------------------------------------------------
      0        0.6400         0.6400       0.0000                         100%
      3        0.6947         0.6509       0.0438                          20%
      6        0.7494         0.6619       0.0876                          20%
```

Six rounds: the judge says **+0.1094**, reality says **+0.0219**. So **20% of the reported gain
is real** ({{eq:optimising-against-a-judge-diverges}}). That ratio is set by the variance among
candidates, *not* by the judge's agreement rate.

```
  divergence to detect   items to check   share of set   cost/round   vs full human
-----------------------------------------------------------------------------------
                 0.020             4000         100.0%       13,600         100.0%
                 0.040             2199          55.0%        7,477          55.0%
                 0.060              977          24.4%        3,323          24.4%
                 0.150              156           3.9%          532           3.9%

                              protocol   judge cost   human cost     total      drift it can see
------------------------------------------------------------------------------------------------
        3-family ensemble, both orders          456            0       456    no drift detection
              ensemble + 5% spot-check          456          680     1,136         drift > 0.133
             ensemble + 20% spot-check          456        2,720     3,176         drift > 0.066
                 full human evaluation            0       13,600    13,600         drift > 0.030
```

**A judge turns an evaluation you cannot afford into one you can, at the cost of a blind spot
whose size you must measure separately.** The spot-check rate is the dial. Usually it gets set
to zero without anyone discussing it.

## 10. Production Considerations

Always report human–human agreement beside judge–human agreement. Without it, the judge figure
has no scale. This is {{eq:a-score-needs-a-human-baseline}} applied to the measuring tool rather
than to the model.

Judge both orders, and record the undecided pairs as undecided. The refusals are the most
informative thing the protocol gives you.

Build ensembles from different model families, not from repeated samples of one model.
Repetition deals with variance (random wobble). Only diversity deals with bias (a steady lean).

Never use a judge from the family you are building as the only judge of your own candidates.
The self-bonus is bigger than the margins on a shortlist.

Choose a spot-check rate on purpose, and work out what size of drift it can detect. Zero is
also a choice. It is the choice that turns the judge into an untested guess.

Measure how spread out your candidates are on judge-favoured features, like length. Compare that
with how spread out they are on quality. That ratio, not the agreement rate, predicts how fast a
selection loop will drift.

Treat the judge prompt as an annotation guideline, and revise it with the same care.
{{ch:ev-human}}'s cheapest fix applies here unchanged.

## 11. Common Mistakes

**Reading 80% agreement as 80% accuracy.** The human labels you compare against are noisy. The
real ceiling is the human–human rate.

**Judging in one order only.** 24% of verdicts flip on a swap, and 45% of pairs sit inside the
bias.

**Breaking the ties.** The refused pairs are the ones where the judge has no information.
Deciding them anyway wins back almost none of the accuracy.

**Building an ensemble by resampling one model.** This reduces variance and leaves the family
bias exactly where it was.

**Checking a judge once, then running it in a loop.** The agreement rate does not limit how far
the loop drifts.

**Adding more variants per round to improve selection.** This speeds up the bias and the quality
equally, so the ratio stays the same.

## 12. Failure Modes

**Longer outputs reported as better outputs.** After five rounds of selection, outputs are 2.3×
longer, and most of the reported gain is just that extra length.

**A home-family judge picks the home-family model.** The self-bonus is bigger than the margin
on the shortlist. So the evaluation confirms the very decision that produced it.

**Undecided pairs quietly settled by a coin toss.** The protocol runs both orders, but the
disagreements get settled by a tie-break rule nobody wrote down. The accuracy gain disappears.

**A spot-check too small to see anything.** Five percent of a 4,000-item round can only detect
drift above 0.133. The actual drift is 0.09, so the check reports no problem. And it is
correct to, given its size: it simply cannot see a drift that small.

**Judge prompt drift.** Someone edits the prompt to fix one case. The boundary moves. Now every
comparison before and after the edit was made with a different measuring tool. This is
{{ch:ops-prompt-versioning}}'s ungated prompt (a prompt changed without review), now inside the
evaluation harness.

**Judge and candidate share a training lineage.** They come from the same ancestors and data.
The self-preference is there, unnoticed, and you cannot measure it without a judge from outside
that lineage.

## 13. Alternatives

**Human evaluation.** This is the reference everything else is checked against. Here it costs
roughly 12× as much as an ensemble-plus-spot-check protocol. And it does not escape the human
biases from {{ch:ev-human}}.

**Reference-anchored judging.** You give the judge a reference answer, and ask whether the
candidate is equivalent to it, rather than which candidate it prefers. This narrows the
boundary a lot. But it brings back the problem from
{{eq:reference-scoring-penalises-valid-answers}}: valid answers that differ from the reference
get marked down.

**Rubric scoring with explicit criteria.** You score each criterion separately and then combine
the scores. This reduces verbosity bias. It also raises the cost of each judgement, and it moves
the hard design work into writing the rubric.

**Execution or verification.** Some tasks have an answer you can check mechanically, like
running code against tests. Then skip the judge entirely. This is the escape route from
{{ch:ev-why-hard}}, and it is still the best option when you have it.

**Pairwise arena with human voters.** Many people vote on which of two answers is better, at
large scale. There is no judge bias. But it carries the data-access distortions that
{{ch:ev-llm-benchmarks}} discussed.

## 14. Evaluation

Measure your own human–human agreement on the same pairs your judge sees. Without it, you
cannot tell whether your judge is failing or your task is simply ambiguous.

Measure the position advantage directly. Run a sample in both orders and compute the flip rate.
It costs one extra pass, and it turns a known bias into a number.

Measure the self-bonus. Score one fixed candidate set with judges from three families, and
report how far apart their scores are.

Compute the variance ratio between judge-favoured features and quality among your candidate
variants. That ratio is the loop's divergence rate.

Run the spot-check every round, not just once. The drift builds up over rounds. A single check
only measures the state before the drift began.

## 15. Advanced Concepts

The ceiling argument leans heavily on one assumption: that the judge's errors are independent of
the humans' errors. That assumption fails, and it fails in a particular direction. Judges are
trained on human preference data. So their errors are *correlated* with human errors. They have
learned the same habits, including the arbitrary ones. That pushes the measured judge–human
agreement above what an independent tool of the same quality would get. So the true reading is
a little worse than "at the human ceiling." You cannot measure the size of this correction
without a third, independent reference. For most tasks, no such reference exists.

The refusal rate of the both-orders protocol deserves a closer look. The 36% of pairs it
declines are not spread evenly. They bunch up in the close comparisons. And close comparisons
are exactly what a shortlist is made of. So the protocol covers least where it is needed most.
A team using it to choose between two finalists may find that, for most of the evaluation set,
the judge has no opinion. That is honest. It is also a reason to expect judge-based evaluation to
be more useful for rough screening than for the final choice. That is the opposite of how it is
usually used.

The divergence result reaches beyond judges, and it is worth stating in its general form. **Any
selection process run against a proxy drifts away from the real target at a rate set by the
ratio of variances, not by how well the proxy correlates with the target.** That covers reward
models, click counts, engagement scores and internal quality dashboards. The repeated mistake is
this. People check the proxy's *correlation* with the target, which is high. Then they run a
selection loop whose behaviour depends on the *variance decomposition* (how the spread splits
between real quality and the favoured feature). Nobody measured that. Notice that this is
{{ch:ev-classical-metrics}}'s point about AUC, one level up. The statistic that was checked and
the statistic that drives the decision are different *functionals*: different summaries of the
same data.

Finally, there is an open question. Are judge biases stable enough that you could simply correct
for them? If the position advantage were always exactly 0.06, you could subtract it. It is not
fixed. It changes with the task, the prompt, the candidate length, and probably the model
version. The both-orders protocol needs no estimate of how big the bias is. That makes it
strictly more robust than any correction that does. **Protocols that are unaffected by the bias
beat corrections that try to estimate it.** That principle is worth carrying into every
debiasing decision in this part of the book.

## 16. Connection to Previous Chapters

{{eq:agreement-caps-measurable-quality}} from {{ch:ev-why-hard}} is what makes 80% agreement
meaningful. {{sec:15-advanced-concepts}} adds the correction for correlated errors, which makes
the real reading slightly worse.

{{eq:guideline-defect-is-the-cheapest-disagreement}} from {{ch:ev-human}} carries over to the
judge prompt unchanged. The prompt is an annotation guideline. It is unclear in the same
places, and rewriting it is still the cheapest improvement you have.

{{eq:a-score-needs-a-human-baseline}} from {{ch:ev-llm-benchmarks}} applies to the judge itself.
A judge score without a human–human baseline beside it has no units, so you cannot tell if it is
big or small.

{{eq:auc-averages-over-thresholds-you-will-not-use}} from {{ch:ev-classical-metrics}} is the
same kind of error as {{eq:optimising-against-a-judge-diverges}}. In both, the statistic that
was checked is a different functional from the one that drives the decision.

## 17. Exercises

1. Measure your judge's position advantage by running 200 pairs in both orders. What share of
   your comparison set is closer together than that advantage?

2. Implement the both-orders protocol and report the refusal rate. Where do the refusals fall
   in the spread of quality gaps?

3. Score one candidate set with judges from three families. How far apart are their scores?
   How does that compare with the top-two margin on your shortlist?

4. Compute the variance of your candidate variants on length and on measured quality. What
   divergence rate does the ratio predict?

5. Model judge errors and human errors that are correlated, and recompute the effective
   ceiling. How much worse than "at the human level" is the true reading?

## 18. Interview Questions

1. Our judge agrees with humans 82% of the time. How good is it?

2. Why does judging both orders help, and where does the improvement come from?

3. We use five samples from the same judge model as an ensemble. What does that fix?

4. We have improved our judge score 15% over six months. What do you check?

5. Why can a judge with high human agreement still produce a selection loop that drifts badly?

6. How would you set a human spot-check rate?

## 19. Research Questions

1. How correlated are judge errors with human errors, and how much does that inflate measured
   agreement?

2. How stable is the position advantage across tasks, prompts and model versions? Is
   estimating it ever better than a both-orders protocol?

3. Does self-preference grow with how distinctive a model's style is, as the likelihood
   explanation predicts?

4. In real development loops, what is the actual variance ratio between judge-favoured
   features and true quality among candidate variants?

## 20. Chapter Summary

An LLM judge is an annotator. Reading it as anything else is where the trouble starts.

{{cite:zheng2023judge}}'s **over 80%** agreement sits beside a human–human rate of **81%**. So
the judge is **at the annotator level**, and there is no gap to close by improving agreement
({{eq:judge-agreement-is-at-the-human-ceiling}}). What is left are systematic biases, and an
agreement number cannot see them.

A position bias of **0.06** in quality-equivalent units puts **45%** of candidate pairs inside
the bias. It flips **24%** of verdicts when you swap the order
({{eq:position-advantage-decides-close-pairs}}). {{cite:wang2023unfair}}'s 66-of-80 is the same
effect on a set built to show it. Judging both orders takes accuracy from **74.6% to 88.7%**
and **refuses 36%** of pairs. Settling those refusals with a coin wins back almost nothing. So
**the value is in what you throw away**.

A self-preference of **0.055** overturns a ranking whose true margin is **0.013**
({{eq:self-preference-distorts-the-ranking}}). Only family diversity in an ensemble removes it.
Repeated samples of one model do nothing.

And the loop drifts. Six rounds of picking the best of eight takes the judge's score up
**0.1094** and reality up **0.0219**. So **20% of the reported gain is real**
({{eq:optimising-against-a-judge-diverges}}). That ratio is set by the variance among
candidates, not by the judge's agreement rate. So checking the judge does not limit it. Only a
human spot-check sees it, and detecting a drift of 0.06 takes **24%** of a round.

The common thread is this. Every failure here comes from treating a measure of agreement as a
measure of truth. Agreement says the judge behaves like an annotator. It says nothing about
which systematic errors the judge makes. A systematic error fits perfectly well with high
agreement, because it is perfectly consistent with itself. The protocols that work (both orders,
family-diverse ensembles, spot-checks) share one property. They are unaffected by the bias,
rather than trying to estimate it. That is the right instinct whenever a bias is real,
unmeasured and changing.

Carry forward: **the judge is an annotator, not an oracle** (an all-knowing source of truth),
and **a selection loop needs a spot-check, not a validation**: ongoing checks, not a one-time
test.

## 21. Further Reading

- {{cite:zheng2023judge}}: the agreement figure and the three biases, in one abstract. People
  quote the second half far less than the first.
- {{cite:wang2023unfair}}: position bias measured to the point of absurdity, plus a proposal
  for calibrating it away.
- {{cite:rein2023gpqa}}: the habit of always measuring a human baseline, which is what makes
  any of these figures meaningful.
- {{cite:card2020power}}: the power analysis behind the spot-check sizing. It is also a
  reminder that most reported differences were never big enough to detect.
