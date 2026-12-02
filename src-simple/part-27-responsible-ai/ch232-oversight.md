---
id: rai-oversight
number: 232
part: XXVII
tier: full
status: draft
requires: [approval-quality-falls-with-volume, a-low-rejection-rate-trains-approval,
           stated-reasons-need-not-be-actual-reasons, an-explanation-serves-one-audience]
provides: [review-helps-only-when-catch-exceeds-override-odds,
           an-explanation-raises-confidence-faster-than-accuracy,
           oversight-is-a-conjunction-of-preconditions,
           reviewers-bear-the-cost-of-rejecting-not-approving]
citations: [turpin2023faithfulness, guo2017calibration, kadavath2022, ribeiro2016lime]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the condition under which adding a human reviewer makes a system better than the model
  on its own. You will also check that condition using two measured numbers: how often the
  reviewer catches the model's mistakes (the *catch rate*), and how often they wrongly overturn
  its correct answers (the *override rate*).
- Compute the model accuracy above which a fixed review process makes the system *worse*.
- Measure how the material a reviewer is shown changes two separate things: how accurate they
  are, and how confident they feel. You will learn to spot when those two move apart.
- Score an oversight setup on four things: *authority*, *information*, *time* and *incentive*.
  Then find the *binding constraint*, the one weakest factor that holds everything else back.
- Compute the *certainty threshold* that a reviewer's own incentives set. This is how sure a
  reviewer has to be that something is wrong before saying no makes sense for them personally.

## 2. Why This Matters

Four earlier chapters in this book (on bias, interpretability, privacy and regulation) all
ended with the same answer: "a human reviews the output". That answer is also the least measured
claim in any of those chapters.

The claim can be tested. Take a setup where the model suggests an answer and a person makes the
final call. We call this *model-proposes / human-disposes*. Across five tasks, this team beats
the model alone in **4 of 5** cases. But it beats **the better of its two members in only 2**.
On average, it scores **−0.28 points** *below* that better member. In plain words: adding a
person usually helps the model, but the pair is often no better than the stronger one working
alone.

The reason fits in one simple formula. A reviewer catches errors, but a reviewer also makes new
ones. So review helps exactly when the ratio of catches to wrong overturns is higher than the
model's own *odds* of being right
({{eq:review-helps-only-when-catch-exceeds-override-odds}}). ("Odds" means how many times more
often the model is right than wrong.) For a fraud-alert queue, the bar is **15.7**. The
reviewer's ratio is **5.5**. So reviewing makes the results worse, and from the outside it looks
like careful work.

It gets worse. The bar goes up as the model gets better. Keep the same reviewer, and review
helps only up to **0.921** model accuracy. Above that, it hurts.

What the reviewer is shown changes their catch rate more than anything else. It changes their
confidence even more. Show them an explanation that sounds right but is wrong, and their catch
rate drops to **0.19**. At the same time their confidence rises from **0.54 to 0.78**
({{eq:an-explanation-raises-confidence-faster-than-accuracy}}). They get surer while getting
worse.

Then there are the *preconditions*, the things that must be true before review can work at all.
Authority, information, time and incentive **multiply** together
({{eq:oversight-is-a-conjunction-of-preconditions}}). Time or information is the weakest link in
**5 of 6** setups. Checking one item properly takes **16.0 minutes**, but the reviewer gets 90
seconds. And rejecting costs the reviewer **79×** as much as approving. Yet rejecting costs the
organisation **2.3× less** than approving. That is an *inversion* (the incentives point the wrong
way) by a factor of **182**. The result: a sensible reviewer looking after their own interests
needs to be **94%** certain before they say no
({{eq:reviewers-bear-the-cost-of-rejecting-not-approving}}).

## 3. Prerequisites

This chapter builds on four results from earlier chapters, plus two research papers.

{{eq:approval-quality-falls-with-volume}} from {{ch:sec-permissions}} showed that approvals get
worse as their number grows. That is the *volume* half of this chapter's story. The *accuracy*
half is here. The two halves meet at the reviewer's time budget: how many seconds they get per
item.

{{eq:a-low-rejection-rate-trains-approval}} from the same chapter is the observation: when
reviewers rarely reject, everyone learns to approve. The incentive arithmetic in
{{sec:9-practical-example}} is the mechanism behind it. The **94%** threshold is why the
rejection rate falls.

{{eq:stated-reasons-need-not-be-actual-reasons}} from {{ch:rai-interpretability}} said that the
reasons a model gives need not be its real reasons. Here that becomes a measured effect on a
person. We look at what happens when a reviewer is shown the kind of unfaithful reasoning studied
by {{cite:turpin2023faithfulness}}.

{{eq:an-explanation-serves-one-audience}} from the same chapter said one explanation can only
serve one audience well. That is why the material a reviewer needs and the material a regulator
needs are not the same document.

{{cite:guo2017calibration}} studied *calibration*: whether a model's stated confidence matches how
often it is actually right. Here calibration becomes a requirement for oversight, not just a nice
modelling detail. {{cite:kadavath2022}} asks whether a model can tell when it does not know. That
matters because sending the right items to a reviewer depends on exactly that signal.

## 4. Intuitive Explanation

There is one sentence that ends most discussions of AI risk: *a human reviews the output*.

It ends the fairness discussion, because a person can spot an unfair outcome for one group. It
ends the interpretability discussion, because a person can ask why. It ends the privacy
discussion, because a person can notice a leak of private data. It ends the regulation
discussion, because every legal framework in use today demands human oversight.

It ends those discussions, and it starts this chapter. That sentence is an *empirical* claim, a
claim about the real world that you can check with data. Yet it is almost never checked. And
when you do check it, the results are not what the sentence suggests.

Start with the strongest version of the claim: the pair is better than the model.

Take five tasks. For each one, measure a model alone, a human alone, and a model-proposes /
human-disposes team (the model suggests, the person decides). Here are the accuracies, written as
model, human, team:

- Content policy: model 0.910, human 0.940, team 0.926.
- Loan adjudication (deciding loan applications): 0.870, 0.790, 0.884.
- Clinical triage (sorting patients by urgency): 0.830, 0.880, 0.892.
- Security review of a diff (a set of code changes): 0.710, 0.760, 0.759.
- Fraud alert disposition (deciding what to do with a fraud alert): 0.940, 0.810, 0.916.

The team beats the model alone in four of five tasks. It beats *the better of its two members*
in only two of five. On average, the team is **−0.28 points** below that better member.

Both facts matter, and they say different things. Adding a reviewer to a model usually helps
the model. But it does not usually produce something better than whichever of the two was
already stronger. And that is exactly what "human oversight makes it safe" quietly claims.

Why does this happen? Because a reviewer does two things, and only one of them is good. They
catch some of the model's errors. They also overturn some of its correct answers.

Let us give these names. Write $a_m$ for model accuracy. Write $c$ for the *catch rate*: how
often the reviewer catches one of the model's errors. Write $f$ for the *false-override rate*:
how often they overturn one of its correct answers. Team accuracy is then
$a_m(1-f) + (1-a_m)c$. In plain words: the team is right when the model was right and the
reviewer left it alone, plus when the model was wrong and the reviewer caught it. The reviewer
improves on the model exactly when

$$c/f > a_m/(1-a_m)$$

The ratio of catches to false overrides has to beat the model's own *odds* of being right. Odds
here means accuracy divided by error rate. A model right 90% of the time and wrong 10% of the
time has odds of 9: it is right nine times for every time it is wrong.

Look at fraud disposition this way. The model is right 94% of the time, so the bar is **15.7**.
The reviewer catches 22% of errors, and wrongly overturns 4% of correct answers. That is a ratio
of **5.5**, far below 15.7. Every hour spent on that queue makes the system slightly worse. And it
leaves a full audit trail (a record that review happened) while doing it. On paper it looks
like good practice.

Now comes the part that should change how you plan. Keep the reviewer fixed: catch rate 0.35,
override rate 0.03. That is a genuinely competent reviewer. Now vary only the model.

- At 0.70 model accuracy, the team gains 8.40 points.
- At 0.85, it gains 2.70.
- At 0.90, it gains 0.80.
- At 0.92, it gains 0.04.
- At 0.95, it *loses* 1.10 points.
- At 0.99, it loses 2.62.

The *break-even* point, where review neither helps nor hurts, is **0.921**. Above that, this
review process makes the system worse.

**The better the model gets, the harder it is for a human to add anything.** Think about where
the reviewer's mistakes come from. They come from overturning correct answers, and the pool of
correct answers grows as the model improves. The errors they might catch come from the model's
mistakes, and that pool shrinks. So a review process that was clearly worth it at launch can
quietly start doing harm after a model upgrade. Nothing in the pipeline changes. Nobody notices.

This is the flip side of the result in {{ch:sec-permissions}}, and it is the same effect. That
chapter showed that a low rejection rate trains people to approve. This chapter shows why the
rejection rate falls in the first place: as the model improves, there is less and less to
reject.

So can anything be done? Yes, two things. And the arithmetic tells you which one matters more.

The first is what the reviewer is shown. We call this the *artefact*: the material placed in
front of the reviewer. Fix the model at 0.88 accuracy and change only the artefact.

- The output alone: catch rate 0.29, team accuracy 0.8884.
- Output plus a *calibrated* confidence (a confidence score that matches how often the model is
  really right): catch 0.41, team 0.9046.
- Output plus a *faithful* explanation (one that reflects how the model really reached its
  answer): catch 0.47, team 0.9135.
- Output plus the source documents: catch 0.52, team **0.9151**.

The source documents give the best row. That is because only they let the reviewer *check the
claim*. Every other artefact only lets the reviewer judge how well the claim is presented.

Now look at the two rows that should worry you.

Output plus an *overconfident* confidence score (one that claims more certainty than the model
deserves): the override rate drops to 0.019, and the catch rate drops to 0.24. Team accuracy is
0.8921. Output plus a *plausible but wrong* explanation (one that sounds sensible but is not
true): override 0.014, catch **0.19**, team 0.8905. That is barely better than showing nothing
at all.

In both cases the reviewer defers more and catches less. And both artefacts were added to help.

Now look at what they did to the reviewer's confidence. With the output alone, the reviewer's
confidence was 0.54. With the overconfident score, 0.71. With the plausible wrong explanation,
**0.78**. That is the highest confidence in the whole table, attached to nearly the lowest
accuracy.

Put the two together as "confidence gained per point of accuracy gained". This tells you how
much surer the reviewer feels for each bit of real improvement.

- Source documents: 4.5.
- Calibrated confidence: 5.6.
- Faithful explanation: 6.0.
- Overconfident score: 46.2.
- Plausible wrong explanation: **115.4**.

In plain words: the wrong explanation makes reviewers feel more than 25 times as reassured per
unit of real progress as the source documents do.

**An explanation is a persuasion artefact before it is an evidence artefact.** It convinces
people first and informs them second. This is {{ch:rai-interpretability}}'s
`stated-reasons-need-not-be-actual-reasons` turning up as a measured effect on a human being. It
is also why {{cite:turpin2023faithfulness}} is a result about oversight, not only about
interpretability.

The overconfident-score row shows the same failure, obtained more cheaply. It is why
{{cite:guo2017calibration}}'s calibration is a requirement for oversight. A confidence score is a
*reliance signal*: it tells the reviewer how much to trust the model. An uncalibrated score points
that signal the wrong way. The reviewer relaxes exactly where they should be paying attention.

The second lever is *where* the reviewer looks. We call this *routing*: choosing which items go
to the reviewer. Reviewing everything, at 1.5 minutes per item, costs 1,500 reviewer-minutes per
thousand items. It lands at 0.8956 team accuracy. Now review only the bottom 20% of items by
model confidence (the ones the model is least sure about). That covers 52% of the model's errors,
lands at **0.9144**, and costs 300 minutes. That is **higher accuracy at 5× less human time**.

But narrower is not always better. The bottom 5% covers only 13% of errors and lands at 0.8908.
That is *below* reviewing everything. **Coverage collapses faster than precision improves.** In
plain words: as you shrink the set you review, the share of errors you see falls faster than the
gain from looking at a more error-rich set. This is {{ch:ev-framework}}'s union result in a
different costume.

And then there is a hard limit. Imagine handing the reviewer *exactly* the model's errors, so
they never get a chance to overturn a correct answer. That is an *oracle*, a perfect guide no
real routing can achieve. Even then the team reaches only 0.9220. That is **4.2 points over the
model.** A reviewer who catches 35% of errors catches 35% of errors, however perfectly you point
them at the right items.

**Routing is worth a great deal, but it is not the binding constraint.** The catch rate is. And
the artefact table above showed what moves the catch rate.

That is the accuracy half of the story. The second half asks whether the reviewer can act at
all. This is where most real setups fail, before accuracy even matters.

Four things have to be true:

- **Authority**: the reviewer can actually change the outcome.
- **Information**: they have enough facts to judge it.
- **Time**: they have enough time to use those facts.
- **Incentive**: they are not punished for saying no.

These combine as a *product*: you multiply them together. That means three out of four is not
75% of an oversight process. If any one factor is zero, the whole product is zero. What you
have left is a decision record with no real decision in it.

Score six setups, each factor between 0 and 1.

- Release sign-off by the owner of the system: 0.90 authority, 0.55 information, 0.70 time, 0.60
  incentive. Product **0.2079**.
- A reviewer approves each action an AI agent takes: 0.85, 0.30, 0.20, 0.35. Product **0.0179**.
- A named "accountable executive": 0.99, 0.15, 0.10, 0.45. Product **0.0067**.

The accountable executive is the worst in the table, despite near-perfect authority. Authority
without information or time is just a signature.

Time or information is the binding constraint in **five of six** setups. Yet neither is what
organisations talk about when they design oversight. They talk about authority: who signs. And
authority is almost never what is missing.

Then there is *coverage*: what share of all decisions the setup actually touches. Coverage
varies by 500× across the setups. An appeal after a bad decision scores **0.5814**. That is the
best per-item quality in the table. But appeals touch only **0.8%** of decisions. A quarterly
audit sample scores 0.2295 and touches 0.2%. The setups that cover everything are the
low-quality ones.

Multiply quality by coverage, and release sign-off wins at 0.20790. It is ahead of everything
else by an order of magnitude (about ten times). That is not because it is good. It is because
it happens to every release.

**An appeal process is excellent oversight of almost nothing.** That is not an argument against
appeals. It is an argument against counting them as the oversight of the whole system.

Why is time so often the weak link? Because checking one decision properly is not a quick glance.
Here are the steps, with the time each takes and the share of catchable errors it finds:

- Read the model's output: 12 seconds, catches 6% of what is catchable.
- Read the input the model saw: 25 seconds, 11%.
- Check that the cited source really says this: 55 seconds, 31%.
- Check that no relevant source was left out: 180 seconds, 22%.
- Work out the decision again from the policy: 240 seconds, 19%.
- Check it matches past decisions: 300 seconds, 7%.

Complete checking takes **962 seconds — 16.0 minutes.** The reviewer has ninety seconds.

Suppose the reviewer spends those 90 seconds as well as possible, doing the checks with the best
value per second first. Then 90 seconds buys the source check and a read of the output. That
finds **37% of what is catchable**, in **9%** of the time the item really needs.

Doubling the time to 180 seconds reaches only 49%. That is because the next really useful check
takes 180 seconds on its own and does not fit. 300 seconds reaches 70%. Reaching ninety percent
needs 600 seconds, roughly **7× the usual budget**.

**Review time buys coverage in steps, not smoothly.** It is like buying with coins when the next
item costs more than you have: a little extra money buys nothing until you can afford the whole
thing. A small increase in budget is often worth exactly nothing. So the useful question is not
"how long do reviewers get?" It is "which check are we trying to afford?"

And then there is the precondition nobody designs: incentive.

What happens to a reviewer who rejects something? Here are the consequences and how often they
happen:

- They delay a colleague's work: 85% of the time.
- They trigger an escalation meeting: 40%.
- They are overruled by a manager: 55%.
- They turn out to be visibly wrong: 30%.

Add up each cost times its chance and you get the *expected* personal cost of rejecting: **7.55**.
(The expected cost is the average cost you would pay over many such decisions.)

What happens to a reviewer who approves? Nothing anyone can see, 98.8% of the time. In 1.2% of
cases, an incident is later traced back to the approval. Expected personal cost: **0.10**.

**Rejecting costs the reviewer 79× what approving costs.**

Now look at the organisation's side of the ledger. A rejection costs it 2.07 in delay and
escalation. An approval costs it 4.80, because the rare incident is very expensive. So approving
is **2.3× worse** for the organisation, but **79× better** for the reviewer.

**The incentives are inverted by a factor of 182.** (That is roughly 79 times 2.3: the reviewer's
preference and the organisation's preference point in opposite directions, and this is how far
apart they are.)

This gives a number that explains a lot. Picture a reviewer who simply tries to keep their own
expected cost as low as possible. They reject only when the expected cost of approving is higher
than 7.55. That only happens when they are **94% sure** something is wrong.

That is the mechanism behind every near-zero rejection rate anyone has measured, including the
one in {{ch:sec-permissions}}. It is not a statement about the character of reviewers. It is
arithmetic they did not choose and mostly cannot see.

So what changes it? Take the worst setup in the table and apply five *interventions* (changes to
the setup):

- Give the reviewer the sources: the product grows ×2.5, and the threshold stays at 94%.
- Give five minutes per item instead of ninety seconds: ×3.7, threshold unchanged.
- Put the reviewer outside the delivery line (so they do not report to the people whose work
  they review): ×2.0, and the threshold drops to **33%**. Most of the cost of rejecting was
  social, and this removes much of it.
- Re-adjudicate 2% of approvals (have an expert re-decide a small sample later): ×1.6, threshold
  **16%**. This works because it makes a bad approval *visible*.
- Publish the rejection rate: ×1.4, threshold unchanged.

All five together give a product of **0.5063**, which is **28× the baseline**, and a threshold of
**6%**.

Notice the split. The first two interventions buy *capability* (the ability to catch problems)
and leave the incentive alone. The third and fourth buy *incentive* and barely touch capability.
Publishing the rate raises the precondition score without changing any reviewer's personal
calculation on any single item. That seems about right: it is a signal for managers, not an
input to each decision.

**Capability and incentive are separate levers, and each fails without the other.** Giving a
reviewer everything they need to catch a problem does not make it sensible for them to speak up.
Making rejection safe does not give them the time to know when to.

That is the whole chapter, and it answers the sentence it opened with. *A human reviews the
output* is not a *control* (a measure that reliably prevents harm). It is a hypothesis. It has
four preconditions, an accuracy condition, and a measurable way to fail in every direction.

## 5. Formal Explanation

**Team accuracy.** Take a model-proposes / human-disposes pipeline. Let the model accuracy be
$a_m$. Let the reviewer's catch rate be $c = \Pr[\text{override} \mid \text{model wrong}]$, the
chance they overturn the answer given that the model was wrong. Let the false-override rate be
$f = \Pr[\text{override} \mid \text{model right}]$, the chance they overturn it given that the
model was right. Assume that when the model was wrong and the reviewer overrides, the reviewer's
new answer is correct. Then:

$$a_{\text{team}} = a_m(1-f) + (1-a_m)c$$

The reviewer improves on the model if and only if $a_{\text{team}} > a_m$. Rearranged, that is
$(1-a_m)c > a_m f$, which is the same as $c/f > a_m/(1-a_m)$. The right-hand side is the model's
odds of being correct. So the reviewer quality you need grows without limit as $a_m \to 1$. In
plain words: as the model nears perfection, no human reviewer can be good enough. If you keep
$(c, f)$ fixed, break-even is at $a_m^\star = (c/f)/(1 + c/f)$.

**Preconditions.** Model effective oversight as $\Omega = A \cdot I \cdot T \cdot N \cdot \pi$.
The letters stand for authority, information, time, incentive, and coverage $\pi$ (the share of
decisions the setup touches). Using a product is a modelling choice. It is justified because the
factors cannot substitute for each other: none of the four makes up for the absence of another.
The rate of change is $\partial\Omega/\partial x_j = \Omega / x_j$. That means the payoff from
improving a factor is largest for the smallest factor. So the binding constraint is always the
minimum, and improving anything else is, by comparison, wasted effort.

**Reviewer's threshold.** Let $L_R$ be the reviewer's expected cost of rejecting. Let
$L_A^{\max}$ be the cost they bear if a bad approval is later traced back to them. Write p for
the reviewer's belief that the item is bad. A reviewer who minimises their own expected cost
rejects when $p \cdot L_A^{\max} > L_R$, that is, when $p > L_R / L_A^{\max}$. The organisation's
threshold uses its own costs and is far lower. The ratio between the two thresholds is the
incentive inversion.

## 6. Mathematical Foundation

When a reviewer helps:

$$a_{\text{team}} = a_m(1-f) + (1-a_m)c > a_m \iff \frac{c}{f} > \frac{a_m}{1-a_m}$$ (eq:review-helps-only-when-catch-exceeds-override-odds)

With $c = 0.35, f = 0.03$, break-even is $a_m^\star = 0.921$. For the fraud queue, the bar is
**15.7**, but the reviewer's ratio is only **5.5**.

Confidence and accuracy respond to the artefact at different rates. The ratio below is how much
the reviewer's confidence rises for each unit of real team accuracy gained:

$$\frac{\Delta \text{confidence}}{\Delta a_{\text{team}}} = 4.5 \ \text{(sources)}, \quad 115.4 \ \text{(a plausible wrong explanation)}$$ (eq:an-explanation-raises-confidence-faster-than-accuracy)

Effective oversight is a *conjunction*: all the factors must hold at once, so they multiply.

$$\Omega = A \cdot I \cdot T \cdot N \cdot \pi, \qquad \frac{\partial \Omega}{\partial x_j} = \frac{\Omega}{x_j}$$ (eq:oversight-is-a-conjunction-of-preconditions)

Time or information is the binding constraint in **5 of 6** setups. Checking one item fully
takes **16.0 minutes**, against a 90-second budget that reaches only **37%** coverage.

And here is the imbalance that sets the rejection rate:

$$p^\star = \frac{L_R}{L_A^{\max}} = \frac{7.55}{8.0} = 0.94, \qquad \frac{L_R/L_A}{O_A/O_R} = 182$$ (eq:reviewers-bear-the-cost-of-rejecting-not-approving)

In plain words: the reviewer's cost of rejecting (7.55) divided by the worst cost of approving
(8.0) gives the certainty they need, 0.94. The second formula compares the reviewer's cost ratio
with the organisation's cost ratio, and they differ by 182 times.

## 7. Internal Mechanics

The catch/override condition has an uncomfortable property. It gets harder to meet on exactly
the systems where oversight is most often required by law. A regulated decision system is under
pressure to be accurate. Every point of accuracy raises the bar the reviewer must clear. A system
at 0.99 needs a reviewer with a catch-to-override ratio above 99. That means catching most errors
while almost never overturning a correct answer. No human process works like that.

That does not mean oversight is pointless on accurate systems. It means its purpose changes. On a
0.99 system, a reviewer is not there to raise accuracy. They are there to catch errors that are
*a different kind* altogether: a new way of failing, an input the system was never meant to
receive, or a harm the accuracy measure does not count. Those errors are not in the catch rate at
all. So if you judge the setup only by accuracy, the numbers will always tell you to remove it.

The gap between confidence and accuracy has a mechanism worth naming precisely. An explanation
gives the reviewer something easier to judge than the decision itself. They end up judging
whether the writing hangs together, not whether the facts are right. A coherent explanation for a
wrong answer is *harder* to reject than a bare wrong answer. To reject it, you must claim the
reasoning is wrong, not just the conclusion. That is why the wrong-explanation row has both the
lowest catch rate and the lowest override rate. The reviewer is not lazier. They are facing a
better-defended claim. It is like arguing with a confident speaker who has a smooth answer for
everything: it takes more effort to say "no".

Source documents avoid this, because they do not argue. They let the reviewer do a check that
{{cite:ribeiro2016lime}}-style local explanations cannot support. (A *local explanation* tries to
show which parts of one input drove one answer.) With sources, the reviewer compares a claim
against the thing it is about, not against a story about how the claim was produced.

The precondition product works because the factors cannot substitute for each other. The test is
whether more of one factor makes up for less of another. It does not. Doubling an executive's
authority does not give them the 16 minutes. Doubling the time does not give a reviewer the
sources. The factors act as gates, not as trade-offs. A product captures that. A weighted sum
(adding the factors with weights) does not, because in a sum a high score on one factor can hide
a zero on another.

The incentive inversion is the most robust result in the chapter. It survives almost any change
to the specific numbers. The reviewer's costs of rejecting are immediate, certain and easy to
pin on them. The costs of approving are delayed, rare and spread out. Any organisation with those
features (which is most of them) will produce a high rejection threshold, whatever the exact
numbers. The only interventions that move it are ones that make approvals *observable*, meaning a
bad approval can be seen and traced. Telling people to be more careful does not move it.

## 8. Implementation

The first listing measures the team: the model, the human, and the pair.

```python {tier=A name=review-helps-only-when-catch-exceeds-override-odds}
"""A human in the loop is a claim about a team, and teams are measurable.

"A human reviews the output" is the most common answer to every question in the previous four
chapters -- bias, interpretability, privacy, regulation. It is also the least measured.

The claim is that the pair is more accurate than the model alone. That is a testable claim with
a closed form: the reviewer helps only when the rate at which they catch the model's errors
exceeds the rate at which they overturn its correct answers, scaled by the model's own odds of
being right (eq:review-helps-only-when-catch-exceeds-override-odds).

The second half asks what the reviewer is given to review with. An explanation raises the
reviewer's confidence whether or not it reflects the model's actual computation
(cite:turpin2023faithfulness), and confidence and accuracy move at different rates
(eq:an-explanation-raises-confidence-faster-than-accuracy).
"""
# (task, model accuracy, human-alone accuracy, catch rate on model errors,
#  false-override rate on model's correct answers)
TASKS = [
    ("content policy call",        0.91, 0.94, 0.38, 0.02),
    ("loan adjudication",          0.87, 0.79, 0.31, 0.03),
    ("clinical triage note",       0.83, 0.88, 0.46, 0.02),
    ("security review of a diff",  0.71, 0.76, 0.29, 0.05),
    ("fraud alert disposition",    0.94, 0.81, 0.22, 0.04),
]


def team(a_m, c, f):
    """Accuracy of model-proposes / human-disposes."""
    return a_m * (1 - f) + (1 - a_m) * c


print("Model alone, human alone, and the two together.")
print()
print(f"{'task':>30}{'model':>9}{'human':>9}{'team':>9}"
      f"{'vs model':>11}{'vs better member':>19}")
print("-" * 87)
gain_better, beats = 0.0, 0
for name, a_m, a_h, c, f in TASKS:
    t = team(a_m, c, f)
    gm = t - a_m
    gb = t - max(a_m, a_h)
    gain_better += gb
    beats += 1 if gb > 0 else 0
    print(f"{name:>30}{a_m:>9.3f}{a_h:>9.3f}{t:>9.3f}"
          f"{gm * 100:>+10.1f}p{gb * 100:>+18.1f}p")

beats_model = sum(1 for n, am, ah, c, f in TASKS if team(am, c, f) > am)
print()
print(f"the team beats the model alone in {beats_model} of {len(TASKS)} tasks")
print(f"the team beats the better of the two members in {beats} of {len(TASKS)}")
print(f"mean gain over the better member: {gain_better / len(TASKS) * 100:+.2f} points")

print()
print()
print("Why: the reviewer both catches errors and creates them.")
print()
print(f"{'task':>30}{'catch rate':>13}{'false override':>17}"
      f"{'ratio needed':>15}{'ratio actual':>15}{'helps?':>9}")
print("-" * 99)
for name, a_m, a_h, c, f in TASKS:
    need = a_m / (1 - a_m)
    have = c / f
    print(f"{name:>30}{c:>13.2f}{f:>17.2f}{need:>15.1f}{have:>15.1f}"
          f"{('yes' if have > need else 'no'):>9}")

print()
print("A reviewer helps the model only when catch/override exceeds the model's")
print("own odds of being right (eq:review-helps-only-when-catch-exceeds-override-odds).")

print()
print()
print("Which means the bar rises as the model improves.")
print()
C_FIX, F_FIX = 0.35, 0.03
print(f"holding the reviewer fixed at catch={C_FIX:.2f}, override={F_FIX:.2f}")
print()
print(f"{'model accuracy':>18}{'odds of right':>16}{'team accuracy':>16}"
      f"{'change':>11}{'review is':>13}")
print("-" * 74)
for a_m in (0.70, 0.80, 0.85, 0.90, 0.92, 0.95, 0.99):
    t = team(a_m, C_FIX, F_FIX)
    d = t - a_m
    print(f"{a_m:>18.2f}{a_m / (1 - a_m):>16.1f}{t:>16.4f}"
          f"{d * 100:>+10.2f}p{('helping' if d > 0 else 'harmful'):>13}")

BREAK = (C_FIX / F_FIX) / (1 + C_FIX / F_FIX)
print()
print(f"break-even model accuracy: {BREAK:.3f}")
print("above that, this review process makes the system worse")

print()
print()
print("What the reviewer is given to review with.")
print()
# (what the reviewer sees, false-override rate, catch rate, self-reported confidence)
SHOWN = [
    ("the output alone",                       0.030, 0.29, 0.54),
    ("output + model confidence, calibrated",  0.028, 0.41, 0.63),
    ("output + confidence, overconfident",     0.019, 0.24, 0.71),
    ("output + a faithful explanation",        0.026, 0.47, 0.69),
    ("output + a plausible wrong explanation", 0.014, 0.19, 0.78),
    ("output + the source documents",          0.031, 0.52, 0.66),
]
A_M = 0.88
print(f"{'what the reviewer sees':>42}{'override':>11}{'catch':>9}"
      f"{'team acc':>11}{'confidence':>13}")
print("-" * 86)
shown_acc = {}
for name, f, c, conf in SHOWN:
    t = team(A_M, c, f)
    shown_acc[name] = t
    print(f"{name:>42}{f:>11.3f}{c:>9.2f}{t:>11.4f}{conf:>13.2f}")

best_shown = max(shown_acc, key=lambda n: shown_acc[n])
print()
print(f"best: {best_shown} at {shown_acc[best_shown]:.4f}")

print()
print()
print("Confidence and accuracy do not move together.")
print()
print(f"{'what the reviewer sees':>42}{'confidence':>13}{'team accuracy':>16}"
      f"{'confidence per point':>23}")
print("-" * 94)
BASE_CONF = SHOWN[0][3]
BASE_ACC = shown_acc[SHOWN[0][0]]
for name, f, c, conf in SHOWN:
    d_conf = conf - BASE_CONF
    d_acc = shown_acc[name] - BASE_ACC
    if abs(d_acc) < 1e-9:
        rs = f"{'(baseline)':>23}"
    else:
        rs = f"{d_conf / d_acc:>23.1f}"
    print(f"{name:>42}{conf:>13.2f}{shown_acc[name]:>16.4f}{rs}")

WRONG = "output + a plausible wrong explanation"
WRONG_CONF = [s[3] for s in SHOWN if s[0] == WRONG][0]
print()
print(f"a plausible wrong explanation raises confidence from {BASE_CONF:.2f}"
      f" to {WRONG_CONF:.2f}")
print(f"and moves team accuracy from {BASE_ACC:.4f} to {shown_acc[WRONG]:.4f}")

print()
print()
print("And what pointing the reviewer at the right items is worth.")
print()
print(f"{'routing policy':>36}{'reviewed':>11}{'errors covered':>17}"
      f"{'team accuracy':>16}{'minutes / 1k':>15}")
print("-" * 95)
MIN_PER_ITEM = 1.5
ROUTING = [
    ("review everything",                   1.00, 0.35, 0.030),
    ("review the bottom 20% by confidence",  0.20, 0.61, 0.021),
    ("review the bottom 5% by confidence",   0.05, 0.74, 0.017),
    ("oracle: review exactly the errors", 1 - A_M, 0.35, 0.000),
]
ORACLE = "oracle: review exactly the errors"
ALL = "review everything"
NARROW = "review the bottom 5% by confidence"
routed = {}
for name, share, c, f in ROUTING:
    covered = 1.0 if name == ORACLE else min(1.0, share * 2.6)
    t = team(A_M, c * covered, f * share)
    routed[name] = (share, covered, t, share * MIN_PER_ITEM * 1000)
    print(f"{name:>36}{share:>11.0%}{covered:>17.0%}{t:>16.4f}"
          f"{share * MIN_PER_ITEM * 1000:>15.0f}")

BEST_ROUTE = max((n for n, s, c, f in ROUTING if n != ORACLE),
                 key=lambda n: routed[n][2])
print()
print(f"best practical policy: {BEST_ROUTE} at {routed[BEST_ROUTE][2]:.4f}")
print(f"using {routed[ALL][3] / routed[BEST_ROUTE][3]:.0f}x less reviewer time"
      f" than reviewing everything")
print(f"perfect routing is worth {(routed[ORACLE][2] - A_M) * 100:.1f} points over the model")

print(f"""
The first table is the measurement almost nobody makes. Across {len(TASKS)} tasks, the
model-proposes / human-disposes team beats the model alone in {beats_model} of {len(TASKS)}
cases -- and beats **the better of its two members in only {beats}**, with a mean gain over that
better member of {gain_better / len(TASKS) * 100:+.2f} points.

That is not an argument against human oversight. It is an argument against assuming it. The
usual claim is that adding a reviewer can only help, and the arithmetic says otherwise: a
reviewer both catches errors and creates them, and which effect dominates is an empirical
question with a closed-form answer.

The second table gives the form. Team accuracy is `a_m(1 - f) + (1 - a_m)c`, so the reviewer
improves on the model exactly when `c/f > a_m/(1 - a_m)`
(eq:review-helps-only-when-catch-exceeds-override-odds). The reviewer's catch-to-override ratio
has to beat the model's own odds of being right.

`fraud alert disposition` fails that test. The model is right {0.94:.0%} of the time, so the bar
is {0.94 / 0.06:.1f}, and the reviewer's ratio is {0.22 / 0.04:.1f}. Every hour spent reviewing
those alerts makes the system slightly worse, and it looks exactly like diligence.

The third table is why this gets harder rather than easier. Holding a fixed reviewer at
catch={C_FIX:.2f} and override={F_FIX:.2f}, review helps up to a model accuracy of
**{BREAK:.3f}** and hurts above it. **The better the model gets, the harder it is for a human to
add anything** -- the reviewer's own mistakes are drawn from a pool that grows while the errors
they might catch are drawn from one that shrinks.

That is the same structure as ch:sec-permissions' approval queue reached from the opposite
direction. That chapter showed a low rejection rate trains approval; this one shows why the
rejection rate falls in the first place.

The fourth table is about what the reviewer is handed. `{best_shown}` produces the best team
accuracy at {shown_acc[best_shown]:.4f}, because it is the only row that lets the reviewer check
the claim rather than assess the presentation.

The row that matters most is `{WRONG}`. It drops the catch rate to {0.19:.2f} and the override
rate to {0.014:.3f} -- a reviewer who defers more and catches less -- while raising
self-reported confidence from {BASE_CONF:.2f} to {WRONG_CONF:.2f}.

The fifth table makes the divergence explicit: confidence rises fastest exactly where accuracy
does not (eq:an-explanation-raises-confidence-faster-than-accuracy). **An explanation is a
persuasion artefact before it is an evidence artefact**, which is ch:rai-interpretability's
`stated-reasons-need-not-be-actual-reasons` arriving as a measured effect on a person.

An overconfident confidence score does the same thing more cheaply -- {0.019:.3f} override,
{0.24:.2f} catch, {0.71:.2f} confidence. Which is why cite:guo2017calibration's calibration
result is an oversight requirement rather than a modelling nicety: an uncalibrated score is a
reliance signal pointing the wrong way, and cite:kadavath2022 is the question of whether the
model can supply a better one.

The last table has two findings.

The first is that reviewing everything is not the best use of the reviewer.
`{BEST_ROUTE}` reaches {routed[BEST_ROUTE][2]:.4f} against {routed[ALL][2]:.4f} for reviewing
everything, at {routed[BEST_ROUTE][3]:.0f} reviewer-minutes per thousand items instead of
{routed[ALL][3]:.0f} -- **higher accuracy at
{routed[ALL][3] / routed[BEST_ROUTE][3]:.0f} times less human time**, because concentrating
attention raises the catch rate and shrinks the surface on which the reviewer can introduce
errors.

Narrower is not monotonically better. Routing the bottom {0.05:.0%} covers only
{routed[NARROW][1]:.0%} of the model's errors and lands at {routed[NARROW][2]:.4f} -- below
reviewing everything. **Coverage collapses faster than precision improves**, which is
ch:ev-framework's union result in another costume.

The second finding is the harder one. The oracle row hands the reviewer *exactly* the model's
errors, with no opportunity to overturn a correct answer, and reaches {routed[ORACLE][2]:.4f} --
**{(routed[ORACLE][2] - A_M) * 100:.1f} points over the model**. A reviewer who catches
{C_FIX:.0%} of errors catches {C_FIX:.0%} of errors however well you point them.

**Routing is worth a great deal and it is not the binding constraint.** The catch rate is, and
the fourth table said what moves it: give the reviewer the sources, not the presentation.""")
```

## 9. Practical Example

Here are the model, the human, and the pair on each task:

```
                          task    model    human     team   vs model   vs better member
---------------------------------------------------------------------------------------
           content policy call    0.910    0.940    0.926      +1.6p              -1.4p
             loan adjudication    0.870    0.790    0.884      +1.4p              +1.4p
          clinical triage note    0.830    0.880    0.892      +6.2p              +1.2p
     security review of a diff    0.710    0.760    0.759      +4.9p              -0.1p
       fraud alert disposition    0.940    0.810    0.916      -2.4p              -2.4p
```

**The team beats the better of its two members in 2 of 5 tasks.** The mean gain over that
better member is −0.28 points, so on average the team is slightly worse than the best single
member.

```
                          task   catch rate   false override   ratio needed   ratio actual   helps?
---------------------------------------------------------------------------------------------------
           content policy call         0.38             0.02           10.1           19.0      yes
          clinical triage note         0.46             0.02            4.9           23.0      yes
       fraud alert disposition         0.22             0.04           15.7            5.5       no
```

Review helps only when the ratio of catches to false overrides beats the model's odds of being
right ({{eq:review-helps-only-when-catch-exceeds-override-odds}}).

```
    model accuracy   odds of right   team accuracy     change    review is
--------------------------------------------------------------------------
              0.70             2.3          0.7840     +8.40p      helping
              0.90             9.0          0.9080     +0.80p      helping
              0.92            11.5          0.9204     +0.04p      helping
              0.95            19.0          0.9390     -1.10p      harmful
              0.99            99.0          0.9638     -2.62p      harmful
```

**Break-even is 0.921.** Above that model accuracy, this review process makes the system worse.

```
                    what the reviewer sees   override    catch   team acc   confidence
--------------------------------------------------------------------------------------
                          the output alone      0.030     0.29     0.8884         0.54
        output + confidence, overconfident      0.019     0.24     0.8921         0.71
           output + a faithful explanation      0.026     0.47     0.9135         0.69
    output + a plausible wrong explanation      0.014     0.19     0.8905         0.78
             output + the source documents      0.031     0.52     0.9151         0.66

                    what the reviewer sees   confidence   team accuracy   confidence per point
----------------------------------------------------------------------------------------------
             output + the source documents         0.66          0.9151                    4.5
        output + confidence, overconfident         0.71          0.8921                   46.2
    output + a plausible wrong explanation         0.78          0.8905                  115.4
```

**Confidence rises fastest exactly where accuracy does not**
({{eq:an-explanation-raises-confidence-faster-than-accuracy}}). The reviewer feels surest in the
rows where they are doing worst.

```
                      routing policy   reviewed   errors covered   team accuracy   minutes / 1k
-----------------------------------------------------------------------------------------------
                   review everything       100%             100%          0.8956           1500
 review the bottom 20% by confidence        20%              52%          0.9144            300
  review the bottom 5% by confidence         5%              13%          0.8908             75
   oracle: review exactly the errors        12%             100%          0.9220            180
```

Routing the least-confident 20% of items gives higher accuracy for **5× less reviewer time**.
Perfect routing is worth **4.2 points** and no more, because the reviewer's catch rate sets the
ceiling.

The second listing scores the oversight setups on the four preconditions.

```python {tier=A name=oversight-is-a-conjunction-of-preconditions}
"""Oversight needs authority, information, time and incentive. Missing one makes it ceremony.

The first listing asked whether a reviewer improves accuracy. This one asks what has to be true
for them to be able to.

Four things: the authority to change the outcome, information sufficient to judge it, time
enough to use that information, and an incentive that does not punish them for saying no. Those
compose as a product, not a sum -- an arrangement with three of the four produces a decision
record and no decision (eq:oversight-is-a-conjunction-of-preconditions).

The fourth is the one nobody designs. The person who rejects absorbs a delay, an escalation and
a chance of being visibly wrong; the person who approves absorbs nothing observable. The
organisation's costs run the other way
(eq:reviewers-bear-the-cost-of-rejecting-not-approving).
"""
# (arrangement, authority, information, time, incentive, share of decisions touched)
ARRANGEMENTS = [
    ("release sign-off by the owner",      0.90, 0.55, 0.70, 0.60, 1.000),
    ("reviewer approves each agent action", 0.85, 0.30, 0.20, 0.35, 1.000),
    ("a nominated accountable executive",  0.99, 0.15, 0.10, 0.45, 1.000),
    ("an ombudsman with escalation power", 0.75, 0.70, 0.65, 0.85, 0.030),
    ("appeal after an adverse decision",   0.95, 0.80, 0.85, 0.90, 0.008),
    ("a quarterly audit sample",           0.40, 0.85, 0.90, 0.75, 0.002),
]
NAMES = ["authority", "information", "time", "incentive"]

print("Four preconditions, and they multiply.")
print()
print(f"{'arrangement':>38}{'auth':>8}{'info':>8}{'time':>8}{'incent':>8}"
      f"{'product':>10}{'binding':>14}")
print("-" * 94)
prod = {}
for name, a, i, t, n, cov in ARRANGEMENTS:
    p = a * i * t * n
    prod[name] = (p, cov)
    binding = NAMES[[a, i, t, n].index(min(a, i, t, n))]
    print(f"{name:>38}{a:>8.2f}{i:>8.2f}{t:>8.2f}{n:>8.2f}{p:>10.4f}{binding:>14}")

print()
print(f"best per-item quality: {max(prod, key=lambda n: prod[n][0])}"
      f" at {max(p for p, c in prod.values()):.4f}")
print("time or information is binding in "
      f"{sum(1 for nm, a, i, t, n, c in ARRANGEMENTS if min(a, i, t, n) in (i, t))}"
      f" of {len(ARRANGEMENTS)} arrangements")

print()
print()
print("And quality is not the whole story, because coverage varies by 500x.")
print()
print(f"{'arrangement':>38}{'per-item quality':>19}{'decisions touched':>20}"
      f"{'effective oversight':>22}")
print("-" * 99)
eff = {}
for name, a, i, t, n, cov in ARRANGEMENTS:
    e = prod[name][0] * cov
    eff[name] = e
    print(f"{name:>38}{prod[name][0]:>19.4f}{cov:>20.3%}{e:>22.5f}")

best_eff = max(eff, key=lambda n: eff[n])
best_qual = max(prod, key=lambda n: prod[n][0])
print()
print(f"highest effective oversight: {best_eff} at {eff[best_eff]:.5f}")
print(f"highest per-item quality:    {best_qual} at {prod[best_qual][0]:.4f}"
      f" but {prod[best_qual][1]:.1%} coverage")

print()
print()
print("Why `time` is binding: what checking one item actually requires.")
print()
# (verification step, seconds, share of catchable errors it would catch)
STEPS = [
    ("read the model's output",                12, 0.06),
    ("read the input the model saw",           25, 0.11),
    ("check the cited source says this",       55, 0.31),
    ("record the reason for the decision",     40, 0.01),
    ("check the applicant's history",         110, 0.03),
    ("check no relevant source was omitted",  180, 0.22),
    ("re-derive the decision from policy",    240, 0.19),
    ("check consistency with past decisions", 300, 0.07),
]
TOTAL_SEC = sum(s for n, s, v in STEPS)
print(f"{'verification step':>40}{'seconds':>10}{'errors it catches':>20}"
      f"{'value per second':>19}")
print("-" * 89)
for name, sec, val in sorted(STEPS, key=lambda s: -s[2] / s[1]):
    print(f"{name:>40}{sec:>10}{val:>20.0%}{val / sec:>19.5f}")

print()
print(f"verifying one item completely: {TOTAL_SEC} seconds ({TOTAL_SEC / 60:.1f} minutes)")


def greedy(budget):
    """Highest error coverage reachable inside a time budget."""
    left, got, done = budget, 0.0, 0
    for name, sec, val in sorted(STEPS, key=lambda s: -s[2] / s[1]):
        if sec <= left:
            left -= sec
            got += val
            done += 1
    return got, done, budget - left


print()
print()
print("What a reviewer covers inside the time they are given.")
print()
print(f"{'time allowed':>16}{'steps completed':>18}{'seconds used':>15}"
      f"{'catchable errors covered':>27}")
print("-" * 76)
BUDGET = 90
cover = {}
for b in (30, 90, 180, 300, 600, TOTAL_SEC):
    got, done, used = greedy(b)
    cover[b] = got
    print(f"{b:>13} s{done:>15} of 8{used:>15}{got:>27.0%}")

print()
print(f"at the usual {BUDGET}-second budget the reviewer covers {cover[BUDGET]:.0%}"
      f" of what is catchable")
print(f"which is {BUDGET / TOTAL_SEC:.0%} of the time the item needs")

print()
print()
print("Now the precondition nobody designs: what it costs to say no.")
print()
# (action, consequence, cost to the reviewer, cost to the organisation, probability)
CONSEQ = [
    ("reject", "delays a colleague's work",          3.0,   1.0, 0.85),
    ("reject", "triggers an escalation meeting",     2.5,   2.0, 0.40),
    ("reject", "the reviewer is overruled",          4.0,   0.5, 0.55),
    ("reject", "the reviewer is visibly wrong",      6.0,   0.5, 0.30),
    ("approve", "nothing observable happens",        0.0,   0.0, 0.988),
    ("approve", "an incident is traced to this",     8.0, 400.0, 0.012),
]
print(f"{'action':>10}{'consequence':>36}{'cost to reviewer':>19}"
      f"{'cost to org':>14}{'probability':>14}")
print("-" * 93)
rev = {"reject": 0.0, "approve": 0.0}
org = {"reject": 0.0, "approve": 0.0}
for act, cons, rc, oc, p in CONSEQ:
    rev[act] += rc * p
    org[act] += oc * p
    print(f"{act:>10}{cons:>36}{rc:>19.1f}{oc:>14.1f}{p:>14.3f}")
print("-" * 93)
print(f"{'EXPECTED':>10}{'reject':>36}{rev['reject']:>19.2f}{org['reject']:>14.2f}")
print(f"{'':>10}{'approve':>36}{rev['approve']:>19.2f}{org['approve']:>14.2f}")

rev_ratio = rev["reject"] / rev["approve"]
org_ratio = org["approve"] / org["reject"]
print()
print(f"to the reviewer, rejecting costs {rev_ratio:.0f}x what approving costs")
print(f"to the organisation, approving costs {org_ratio:.1f}x what rejecting costs")
print(f"the incentives are inverted by a factor of {rev_ratio * org_ratio:.0f}")

INCIDENT = [c for a, cs, c, o, p in CONSEQ if cs.startswith("an incident")][0]
THRESHOLD = rev["reject"] / INCIDENT
print()
print(f"a reviewer minimising their own cost rejects only when they are"
      f" {THRESHOLD:.0%} sure")
print("which is why measured rejection rates sit near zero (ch:sec-permissions)")

print()
print()
print("What actually moves each precondition.")
print()
# (intervention, delta authority, info, time, incentive, reviewer reject-cost multiplier,
#  reviewer approve-cost multiplier)
FIXES = [
    ("give the reviewer the sources",        0.00, 0.45, 0.00, 0.00, 1.00, 1.00),
    ("budget 5 minutes instead of 90 s",     0.00, 0.00, 0.55, 0.00, 1.00, 1.00),
    ("reviewer outside the delivery line",   0.05, 0.00, 0.00, 0.30, 0.35, 1.00),
    ("re-adjudicate 2% of approvals",        0.00, 0.00, 0.00, 0.20, 1.00, 6.00),
    ("publish the rejection rate",           0.00, 0.00, 0.00, 0.15, 1.00, 1.00),
]
BASE = ARRANGEMENTS[1]
print(f"applied to `{BASE[0]}`, product {prod[BASE[0]][0]:.4f}, "
      f"threshold {THRESHOLD:.0%}")
print()
print(f"{'intervention':>38}{'new product':>14}{'improvement':>14}"
      f"{'new threshold':>16}")
print("-" * 82)
for name, da, di, dt, dn, mr, ma in FIXES:
    a = min(1.0, BASE[1] + da)
    i = min(1.0, BASE[2] + di)
    t = min(1.0, BASE[3] + dt)
    n = min(1.0, BASE[4] + dn)
    p = a * i * t * n
    thr = min(1.0, (rev["reject"] * mr) / (INCIDENT * ma))
    print(f"{name:>38}{p:>14.4f}{p / prod[BASE[0]][0]:>13.1f}x{thr:>16.0%}")

a = min(1.0, BASE[1] + sum(f[1] for f in FIXES))
i = min(1.0, BASE[2] + sum(f[2] for f in FIXES))
t = min(1.0, BASE[3] + sum(f[3] for f in FIXES))
n = min(1.0, BASE[4] + sum(f[4] for f in FIXES))
ALL_P = a * i * t * n
ALL_THR = min(1.0, rev["reject"] * 0.35 / (INCIDENT * 6.0))
print("-" * 82)
print(f"{'all five together':>38}{ALL_P:>14.4f}"
      f"{ALL_P / prod[BASE[0]][0]:>13.1f}x{ALL_THR:>16.0%}")

print(f"""
The first table is the audit this chapter exists for. Six oversight arrangements, scored on the
four things a reviewer needs, and the scores **multiply**
(eq:oversight-is-a-conjunction-of-preconditions). The best per-item quality in the table is
{max(p for p, c in prod.values()):.4f}; the worst, `{ARRANGEMENTS[2][0]}`, is
{prod[ARRANGEMENTS[2][0]][0]:.4f} despite near-perfect authority, because authority without
information or time is a signature.

Time or information is the binding constraint in
{sum(1 for nm, a2, i2, t2, n2, c in ARRANGEMENTS if min(a2, i2, t2, n2) in (i2, t2))} of
{len(ARRANGEMENTS)} arrangements, and neither is what organisations discuss when they design
oversight. They discuss authority, which is almost never the constraint.

The second table adds coverage and produces the trade-off that makes this hard. The
high-quality arrangements -- appeal, audit, ombudsman -- touch between {0.002:.1%} and
{0.03:.0%} of decisions. The full-coverage arrangements are the low-quality ones.
`{best_eff}` wins on the product at {eff[best_eff]:.5f}, and `{best_qual}` has the best per-item
quality at {prod[best_qual][0]:.4f} while touching {prod[best_qual][1]:.1%} of decisions.

**An appeal process is excellent oversight of almost nothing.** That is not an argument against
appeals; it is an argument against counting them as the oversight of the system.

The step table is why `time` is binding, and it is the most concrete thing in this chapter.
Verifying one item completely takes {TOTAL_SEC} seconds -- {TOTAL_SEC / 60:.1f} minutes -- and
the checks that catch the most errors are the expensive ones: `check no relevant source was
omitted` at {180} seconds catches {0.22:.0%}, and `re-derive the decision from policy` at
{240} seconds catches {0.19:.0%}.

At the usual {BUDGET}-second budget, spending optimally, the reviewer covers **{cover[BUDGET]:.0%}
of what is catchable** in {BUDGET / TOTAL_SEC:.0%} of the time the item needs. Doubling the
budget to {180} seconds reaches only {cover[180]:.0%}, because the next genuinely useful check
costs {180} seconds on its own and does not fit. {300} seconds reaches {cover[300]:.0%};
{cover[600]:.0%} coverage needs {600} seconds, roughly {600 / BUDGET:.0f} times the usual
budget.

**Review time buys coverage in steps rather than smoothly**, so a small budget increase is
often worth exactly nothing, and the right question is not "how long do reviewers get" but
"which check are we trying to afford".

The consequence table is the precondition nobody designs. To the reviewer, rejecting has an
expected personal cost of {rev['reject']:.2f} and approving {rev['approve']:.2f} -- **rejecting
costs {rev_ratio:.0f} times what approving costs**. To the organisation the ordering reverses:
approving costs {org['approve']:.2f} against {org['reject']:.2f}, a factor of
{org_ratio:.1f}.

**The incentives are inverted by a factor of {rev_ratio * org_ratio:.0f}**
(eq:reviewers-bear-the-cost-of-rejecting-not-approving), and a reviewer minimising their own
cost rejects only when they are **{THRESHOLD:.0%} sure**. That is the mechanism behind
ch:sec-permissions' measured rejection rates, and it is not a statement about the character of
reviewers. It is arithmetic they did not choose.

The last table is what moves it. `give the reviewer the sources` multiplies the arrangement's
product by {(min(1.0, BASE[1]) * min(1.0, BASE[2] + 0.45) * BASE[3] * BASE[4]) / prod[BASE[0]][0]:.1f}
and does nothing to the threshold. `re-adjudicate 2% of approvals` does the reverse: it leaves
the product nearly unchanged and drops the certainty threshold from {THRESHOLD:.0%} to
{min(1.0, rev['reject'] / (INCIDENT * 6.0)):.0%}, because it makes a bad approval observable.

Together the five reach a product of {ALL_P:.4f} -- {ALL_P / prod[BASE[0]][0]:.1f} times the
baseline -- and a threshold of {ALL_THR:.0%}.

**Capability and incentive are separate levers and each fails without the other.** Giving a
reviewer everything they need to catch a problem does not make it rational for them to say so,
and making rejection safe does not give them time to know when to.""")
```

```
                           arrangement    auth    info    time  incent   product       binding
----------------------------------------------------------------------------------------------
         release sign-off by the owner    0.90    0.55    0.70    0.60    0.2079   information
   reviewer approves each agent action    0.85    0.30    0.20    0.35    0.0179          time
     a nominated accountable executive    0.99    0.15    0.10    0.45    0.0067          time
      appeal after an adverse decision    0.95    0.80    0.85    0.90    0.5814   information
              a quarterly audit sample    0.40    0.85    0.90    0.75    0.2295     authority
```

**Time or information is the binding constraint in 5 of 6** setups
({{eq:oversight-is-a-conjunction-of-preconditions}}).

```
                           arrangement   per-item quality   decisions touched   effective oversight
---------------------------------------------------------------------------------------------------
         release sign-off by the owner             0.2079            100.000%               0.20790
    an ombudsman with escalation power             0.2901              3.000%               0.00870
      appeal after an adverse decision             0.5814              0.800%               0.00465
              a quarterly audit sample             0.2295              0.200%               0.00046
```

```
                       verification step   seconds   errors it catches   value per second
-----------------------------------------------------------------------------------------
        check the cited source says this        55                 31%            0.00564
    check no relevant source was omitted       180                 22%            0.00122
      re-derive the decision from policy       240                 19%            0.00079

    time allowed   steps completed   seconds used   catchable errors covered
----------------------------------------------------------------------------
           90 s              2 of 8             67                        37%
          180 s              4 of 8            132                        49%
          600 s              6 of 8            552                        90%
          962 s              8 of 8            962                       100%
```

Checking one item completely takes **962 seconds — 16.0 minutes**. The 90-second budget covers
only **37%** of what could be caught.

```
    action                         consequence   cost to reviewer   cost to org   probability
---------------------------------------------------------------------------------------------
    reject           delays a colleague's work                3.0           1.0         0.850
    reject           the reviewer is overruled                4.0           0.5         0.550
   approve          nothing observable happens                0.0           0.0         0.988
   approve       an incident is traced to this                8.0         400.0         0.012
---------------------------------------------------------------------------------------------
  EXPECTED                              reject               7.55          2.07
                                       approve               0.10          4.80
```

**Rejecting costs the reviewer 79× what approving costs.** The inversion is **182**, and the
sensible threshold for a self-interested reviewer is to reject only when **94% sure**
({{eq:reviewers-bear-the-cost-of-rejecting-not-approving}}).

```
                          intervention   new product   improvement   new threshold
----------------------------------------------------------------------------------
         give the reviewer the sources        0.0446          2.5x             94%
      budget 5 minutes instead of 90 s        0.0669          3.7x             94%
    reviewer outside the delivery line        0.0351          2.0x             33%
         re-adjudicate 2% of approvals        0.0281          1.6x             16%
----------------------------------------------------------------------------------
                     all five together        0.5063         28.4x              6%
```

## 10. Production Considerations

Measure the team, not the setup on paper. You need four numbers: model accuracy, human-alone
accuracy, catch rate, and override rate. Almost nobody has them.

Measure again after every model upgrade. Break-even moves with $a_m$. A review process that was
worth it can start doing harm with nothing in the pipeline changing.

Give reviewers sources, not explanations. Sources give the highest catch rate and the lowest
confidence gained per point of accuracy. A generated rationale (an explanation the model writes)
does the reverse.

Never show a reviewer an uncalibrated confidence score. It is a reliance signal, and an
uncalibrated one points the wrong way.

Route by confidence at around 20% of items, not 5% and not 100%. Coverage collapses faster than
precision improves.

Score every oversight setup on all four preconditions, and fix the smallest. Authority is almost
never the smallest, and it is almost always what gets discussed.

Budget review time against the real checking steps. If the key check takes 180 seconds, a
120-second budget buys nothing that a 90-second budget did not.

Make approvals observable. Re-adjudicating 2% of approvals moved the rejection threshold from 94%
to 16%. That is more than any capability intervention in the table.

Put reviewers outside the delivery reporting line, so they do not answer to the people whose
work they check. Most of the personal cost of rejecting is social, and this one change moved the
threshold to 33%.

## 11. Common Mistakes

**Treating "a human reviews it" as a control.** It is a hypothesis with four preconditions and an
accuracy condition.

**Assuming a reviewer can only help.** Reviewers overturn correct answers too. Above 0.921 model
accuracy, this particular reviewer does more harm than good.

**Showing a generated rationale to increase trust.** It does increase trust. It also lowers
accuracy.

**Designing for authority.** Authority is the binding constraint in only one of six setups.

**Counting an appeal process as the system's oversight.** It has excellent quality, but over only
0.8% of decisions.

**Urging reviewers to be more careful.** The threshold is 94% because of the cost structure, not
because of attitude.

**Increasing review time by 30%.** Coverage moves in steps, so that small increase buys nothing.

## 12. Failure Modes

**Oversight silently flips after a model upgrade.** The model passes break-even, the pipeline is
unchanged, and the reviewers are now a net source of error.

**The explanation feature ships and the catch rate falls.** Confidence rises, complaints fall,
and nobody connects the two.

**A named accountable executive with no information.** The product is 0.0067. Authority is near
perfect, and the setup meets the legal obligation exactly, while doing almost no real oversight.

**A 90-second SLA on a 16-minute item.** (An *SLA*, or service-level agreement, is the promised
time per item.) This gives 37% coverage, presented as full review.

**A rejection rate of 0.4% read as evidence the system is good.** It is really evidence of a 94%
threshold.

**Routing narrowed to save reviewer time.** Routing only 5% of items lands below reviewing
everything.

## 13. Alternatives

**Remove the reviewer and improve the model.** This makes sense whenever $c/f$ is below the
model's odds of being correct. It is the honest answer for the fraud queue. It also frees the
reviewer for a queue where they do clear the bar.

**Use the reviewer as a sampler, not a gate.** Give up per-item authority but keep measurement:
the reviewer checks a sample instead of approving each item. This matches the audit-sample row's
0.2295 quality, and the findings feed back into improving the model.

**Two independent reviewers on routed items.** This raises the catch rate on the small set of
routed items. It costs twice as much, and only pays off if disagreements are settled by a proper
decision rather than averaged.

**Defer to a human when the model abstains, not based on confidence.** Here the model itself
says "I don't know" (it *abstains*). This needs the model to know when it does not know, which is
{{cite:kadavath2022}}'s question. It is a strictly stronger requirement than
{{cite:guo2017calibration}}'s calibration.

**Appeal after the decision instead of review before it.** This has the highest per-item quality
in the table, at 0.5814, but only 0.8% coverage. It adds to oversight. It does not replace it.

## 14. Evaluation

Run a re-adjudication study. Sample some decisions, and have an expert decide them again
*blind* (without seeing what was decided before). From that, estimate $c$ and $f$ directly.
Without those two numbers, no claim about oversight can be tested.

Compare $c/f$ against $a_m/(1-a_m)$ for each queue, not for the system as a whole. The answer
differs from queue to queue, and the fraud row shows it can be negative.

Run an A/B test on the reviewer's artefact: show different reviewers the output alone, the
sources, or an explanation. Measure accuracy and self-reported confidence separately. The gap
between them is the finding.

Time the checking steps for your own items, and compare against the SLA. Most teams have never
worked out what complete checking costs.

Measure the rejection rate. Separately, ask reviewers how sure they would need to be before
rejecting. The gap between their stated threshold and 94% tells you how much of the cost
structure they can see.

## 15. Advanced Concepts

The team model assumes the reviewer's override is correct whenever the model was wrong. That
makes $c$ look more valuable than it is. In reality, overriding a genuinely wrong answer can
replace it with a second wrong answer. The correct term is $c \cdot q$, where $q$ is the
reviewer's accuracy on the items they choose to override. That strictly raises the bar in
{{eq:review-helps-only-when-catch-exceeds-override-odds}}. It also means that published catch
rates which do not check whether the override was *correct* make the setup look better than it
is.

There is also a *selection effect* in the routing result that a real system will run into.
Routing by confidence sends the reviewer an unrepresentative sample. Low-confidence items are
harder, so the reviewer's own accuracy on them is lower than their average. The 0.9144 figure
assumes the reviewer's $c$ and $f$ stay the same across all confidence levels, and they do not.
The correct measurement estimates $c$ and $f$ separately for each routing bucket. The honest
expectation is that routing's advantage is real, but smaller than the simple calculation
suggests.

The most important limitation is what the accuracy frame leaves out. Everything in this chapter
measures oversight against a metric the system already optimises. On a high-accuracy system,
that frame will always recommend removing the human. But the errors that matter most are often
outside the metric. They might be a category the test set never contained, a harm that is not a
wrong label, or an input the system was never designed to receive. These are called
*out-of-distribution* failures: cases unlike anything the system was built and tested on. A
reviewer adds nothing to $c$ on those. Yet they may be the only thing standing between the
system and a serious incident. **Measuring oversight only against in-distribution accuracy will
reliably recommend deleting the control that handles out-of-distribution failure.** The right
response is to measure the two purposes separately, not to give up on measurement.

Finally, the incentive result suggests a setup that is rarely used. Pay reviewers for calibrated
accuracy, not for throughput (how many items they get through). Score both wrong approvals and
wrong rejections against a later expert re-adjudication. That turns an unobservable approval into
an observable one. According to the intervention table, that is the kind of change that moves
the threshold. But it also brings in every measurement problem {{ch:ev-framework}} raised. A
badly designed reviewer score will be gamed exactly as badly as a badly designed model objective.

## 16. Connection to Previous Chapters

{{eq:approval-quality-falls-with-volume}} from {{ch:sec-permissions}} and this chapter's time
budget are the same limit measured in different units. That chapter's volume is this chapter's
seconds per item: more items means fewer seconds for each.

{{eq:a-low-rejection-rate-trains-approval}} from the same chapter is explained here. The
threshold is **94%** because of a cost structure the reviewer did not choose.

{{eq:stated-reasons-need-not-be-actual-reasons}} from {{ch:rai-interpretability}} becomes a
measured harm. The wrong-explanation row raises confidence to 0.78 and drops the catch rate to
0.19.

{{eq:an-explanation-serves-one-audience}} from the same chapter is why the reviewer's artefact is
the source documents while the regulator's is a model card (a short summary document describing
a model). One document cannot do both jobs.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} is the routing result. The bottom
5% covers only 13% of errors and lands below reviewing everything.

## 17. Exercises

1. Estimate $c$ and $f$ for one of your review queues using blind re-adjudication. Does the queue
   clear its bar?

2. Compute the break-even model accuracy for that reviewer. How far is your current model from
   it?

3. Run an A/B test on the reviewer's artefact. Measure accuracy and confidence separately. What
   is the confidence gained per point of accuracy for each artefact?

4. Score your oversight setups on all four preconditions. Which factor is the smallest? Is it
   the one you have been investing in?

5. Time the checking steps for one type of item. Compute the coverage at your current SLA.

6. Recompute {{eq:review-helps-only-when-catch-exceeds-override-odds}} using the reviewer's
   override accuracy $q$ from {{sec:15-advanced-concepts}}. How much does the bar move?

## 18. Interview Questions

1. Does adding a human reviewer to this pipeline make it more accurate? How would you know?

2. Our model improved from 0.90 to 0.96. What happened to the value of our review step?

3. Why might showing the reviewer the model's reasoning make the system worse?

4. Our rejection rate is 0.3%. What does that tell you?

5. We have a named accountable executive for this system. How much oversight is that?

6. We want to cut review cost by 30%. What is the right way to do it?

## 19. Research Questions

1. How do reviewer catch and override rates change across the range of model confidence in real
   production systems?

2. If you measure an explanation's faithfulness separately, does it predict the explanation's
   effect on reviewer accuracy?

3. Which incentive designs measurably lower rejection thresholds without causing reviewers to
   reject too much?

4. Can the value of oversight on out-of-distribution failures be measured at all? If so, with
   what tool?

## 20. Chapter Summary

*A human reviews the output* is not a control. It is a hypothesis with an accuracy condition and
four preconditions. When you measure it, it fails in every direction.

**The accuracy condition.** A reviewer catches errors and also creates them. So review helps
only when $c/f > a_m/(1-a_m)$ ({{eq:review-helps-only-when-catch-exceeds-override-odds}}). Across
five tasks, the team beat the model in 4 of 5, but beat **the better of its two members in only
2**. The mean gain over that member was **−0.28 points**. The fraud queue's bar is **15.7**,
against a reviewer ratio of **5.5**. And the bar rises with the model. Break-even is at
**0.921**, so a review step can flip from helping to hurting after an upgrade, with nothing else
changing.

**What the reviewer is shown matters more than anything else.** Source documents give the best
team accuracy, at **0.9151**. A plausible wrong explanation gives **0.19** catch rate and **0.78**
confidence. That is **115.4** points of confidence per point of accuracy, against **4.5** for
sources ({{eq:an-explanation-raises-confidence-faster-than-accuracy}}). Routing the least-confident
20% beats reviewing everything, using **5× less time**. Perfect routing is worth **4.2 points**
and no more, because the catch rate sets the limit.

**The preconditions multiply** ({{eq:oversight-is-a-conjunction-of-preconditions}}). Time or
information is the binding constraint in **5 of 6** setups. Authority almost never is, yet it is
almost always what gets designed. Checking one item takes **16.0 minutes** against 90 seconds,
covering **37%**. And an appeal process has the best per-item quality in the table, but over only
**0.8%** of decisions.

**Then comes the arithmetic nobody designs.** Rejecting costs the reviewer **79×** as much as
approving, while costing the organisation **2.3× less**. That is an inversion of **182** and a
**94%** certainty threshold ({{eq:reviewers-bear-the-cost-of-rejecting-not-approving}}). It
explains every near-zero rejection rate ever measured, and it is not about how careful reviewers
are.

**The fixes split cleanly.** Sources and time buy capability and leave the threshold at 94%.
Moving the reviewer out of the delivery line, and re-adjudicating 2% of approvals, buy incentive.
They drop the threshold to 33% and 16%. All together: **28× the baseline product and a 6%
threshold**.

Carry this forward: **measure the team, not the arrangement**, and **fix the smallest of the four
factors**, because they multiply.

## 21. Further Reading

- {{cite:turpin2023faithfulness}} — reasoning that does not reflect what the model actually
  computed. This is the mechanism behind the wrong-explanation row.
- {{cite:guo2017calibration}} — calibration as a reliance signal. An uncalibrated score points
  the reviewer the wrong way.
- {{cite:kadavath2022}} — whether a model can supply the "I don't know" signal that routing
  needs. That is a stronger requirement than calibration.
- {{cite:ribeiro2016lime}} — local explanations, and what they can and cannot let a reviewer
  check.
