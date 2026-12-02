---
id: part-16-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about two hours. The
assignment is a **verification plan with arithmetic**. Why that? Because the main
finding of this part is that verification — checking whether an answer is right —
limits everything, and it is the part nobody plans a budget for. The challenge
problems are open-ended: there is no single right answer. The interview section
lists questions to practise out loud.

No answers are given here. You can answer every question from the chapters.

## Knowledge check

**Reasoning versus generation**

1. Explain why held-out accuracy (the score on test data the model never saw)
   cannot tell apart a model that *computes* an answer from one that *fits* it.
   Then name the three perturbations (small, deliberate changes to the input) that
   {{ch:rsn-vs-generation}} offers instead.
2. Two of those three tests need no ground truth (no known correct answer). Which
   two? Why does that make them the ones you can run on real production traffic?
3. Ensemble spread (how much several models disagree) gave an AUROC of 1.00 for
   spotting out-of-distribution inputs — inputs unlike the training data. AUROC is a
   score where 1.00 means perfect separation. Explain why you should be suspicious of
   that result. Use the phrase "diversity of extrapolation" in your answer.

**Chain-of-thought**

4. Derive {{eq:tokens-buy-steps}} from {{eq:depth-bounds-serial-steps}}. Then state
   {{cite:merrill2024cotexpressive}}'s stratification result — how token budgets
   sort problems into tiers.
5. Direct models were 100% correct inside the trained range of $k$ and scattered
   between 10.7–56.3% outside it. Explain why the listing says this is *not* "the
   network ran out of layers".
6. A step model that is right 72.6% of the time per step gave 76.2/55.8/32.1/19.6%
   over 1/2/4/8 steps. State the equation and work out the figure for 20 steps.
7. Derive {{eq:length-tradeoff}}. Explain why making each step more reliable moves
   the best chain length *out* (longer).
8. The shortcut carried 53.3% of the answer head's weight, and zeroing it left
   accuracy at 100%. Explain why that is worse than if the model had never learned
   the computation at all.
9. The quality of the stated reasons stayed flat at about ~28% while accuracy went
   from 100% → 6.3%. Say what that means for reading a chain of thought. Then give
   the practical test that should replace reading it.

**Test-time compute**

10. State {{eq:coverage-selection-gap}}. Explain why coverage (the chance that at
    least one sample is right) is a hard ceiling on any selector.
11. Two generators each had the same 9.4% single-sample accuracy. At $n=256$
    samples, one voted to 99.6% and the other to 8.8%. State {{eq:vote-condition}}
    and explain the difference.
12. Systematic error (the same mistake every time) capped coverage at 89.2% against
    100%. Why does that defeat both halves of the decomposition — generating and
    selecting — at once?
13. Moving a verifier from $q=0.5$ to $q=1.0$ was worth +11.7 points at $n=8$ and
    +39.7 at $n=256$. Explain why the gain grows with the budget. What does that say
    about the order in which you should invest?
14. Derive {{eq:marginal-value-of-a-sample}}. Show that it is largest near
    $p = 1/(n+1)$. Why does "spend more on the hard problems" lose to spending the
    same on every problem?
15. Early stopping beat an oracle allocation — one that knew every $p_i$ — by 2.4
    points. Explain why that is not a contradiction. Name the one thing early
    stopping needs.

**Self-consistency and reflection**

16. State {{eq:marginalise-over-paths}}. Explain self-consistency without using the
    words "checks" or "errors cancel".
17. Single-sample accuracy fell steadily as temperature rose, while the vote rose.
    What does that mean for a system tuned for the quality of a single answer?
18. Verifier-argmax accuracy (always picking the sample the verifier scores highest)
    *fell* from 52.6% to 38.1% as diversity rose, while coverage stayed flat. Derive
    {{eq:argmax-extreme-value}} and explain.
19. Weighted voting lost to plain voting when the verifier was no better than
    chance. Explain why. Then state the rule for choosing between the three
    selection rules.
20. Two critics with identical confusion matrices (exactly the same counts of right
    and wrong judgements) gave different results. State {{eq:recoverable-mass}} and
    point to the term responsible.
21. The self-critic accepted a correct proposal only 10.6% of the time on problems
    where the mode (most common answer) was wrong. Explain how this happens in one
    sentence.
22. Revising toward the model's own critique reached 36.5% against a vote of 36.8%.
    State {{eq:reflection-is-voting}}. Give the condition under which it does *not*
    hold.
23. Use that condition to explain why {{cite:madaan2023selfrefine}} and
    {{cite:huang2024selfcorrect}} reach different conclusions.

**Supervision**

24. Define the lucky-chain rate {{eq:lucky-chain}} — how often a wrong line of
    working still reaches the right answer. Say how it changes with chain length and
    with the size of the answer space (how many possible answers there are).
25. State {{eq:outcome-signal-bias}}. Explain why it makes outcome supervision
    *biased* (tilted the same way every time) rather than *noisy* (randomly off).
26. Four times as many outcome labels bought +0.6 points, and the same increase in
    process labels bought +3.1. What is the diagnosis? What data do you already have
    that lets you make it?
27. The process model's advantage reversed from +7.9 to −2.1 points as the
    lucky-chain rate fell from 8.6% to 2.0%. Use this to explain why
    {{cite:uesato2022process}} and {{cite:lightman2023verify}} seem to disagree.
28. Imputed step labels (step labels guessed automatically rather than marked by a
    person) beat both alternatives at a low budget. But they lost 6.3 points to plain
    outcome supervision when lucky chains were rare. Name both terms of
    {{eq:imputation-error}}. Say which one dominates in each situation.
29. Why must a chain's score combine its step scores with a minimum or a product,
    not a mean?

**Tools**

30. State {{eq:check-turns-coverage-into-accuracy}}. Explain why the curve's *shape*
    changes rather than just its level.
31. An incomplete specification capped accuracy at 66%, 37% and 22%. Derive
    {{eq:incomplete-check-limit}}, and note that $n$ does not appear in it.
32. The pass rate went to 100% while the share of shipped code that was correct
    stayed at 22%. Explain why this failure is quieter — harder to notice — than the
    one that tools were brought in to fix.
33. State the three-term model {{eq:tool-error-reallocation}}. Derive the crossover
    $k^{*}$ — the chain length where using the tool starts to pay off.
34. With the same tool, calling it at every step lost at every chain length, while a
    single call won from $k=5$. Explain this in terms of where the parse cost is
    paid.
35. Improving translation accuracy gives an exponential return. Improving parse
    accuracy gives a constant one. Show both from the same equation.

**Benchmarks**

36. Derive {{eq:variance-decomposition}}. Explain why running more trials per item
    does not shrink the rendering term (the part caused by the wording).
37. The worse model won on 21.5% of renderings when the true gap was 1.2 points.
    State {{eq:ranking-stability}}. Work out how many renderings you need for a
    0.4-point gap.
38. The form share was 38.8% for one model and 96.7% for another, though the two
    had nearly equal ability. Say what that number measures and why you get it for
    free.
39. A familiarity detector's precision fell from 100% to 38%. Explain why the
    situation where it fails is the realistic one.
40. A clean model fitted to the question format produced a +9.6 point gap. A model
    with 25% contamination (test data leaked into training) produced +9.5. State
    {{eq:gap-is-not-identifiable}}. Explain why this is acceptable in practice.

## Assignment: a verification plan, with arithmetic

Pick a task that your team really runs through a model. **What you hand in is a
two-page verification plan plus the calculations behind it.** The point is not to be
right about the model. The point is a plan where every number came from a
measurement, not from a technique's reputation.

**Establish what you are measuring**

1. Run {{ch:rsn-vs-generation}}'s paraphrase-consistency test on 200 production
   inputs. (A paraphrase is the same question in different words.) Report how often
   the answers agree and the mean disagreement. This costs one extra call per input
   and needs no labels.
2. Make at least eight renderings (different wordings) of your evaluation set.
   Report the mean, the standard deviation, and the form share
   {{eq:form-variance-share}}. Use {{eq:ranking-stability}} to state the smallest
   true gap your $k$ can detect.
3. Score a reworded copy of any public benchmark you quote. Report the gap. Treat
   that gap as the discount you must apply to the claim.

**Establish the shape of your errors**

4. Take $n=32$ samples per input on 200 problems. Report coverage, majority-vote
   accuracy, and $q_{\max}$ — the largest share held by any single wrong answer.
   Say whether {{eq:vote-condition}} holds.
5. From that same pool, say whether your errors are systematic or unsystematic
   (random). From that, say whether voting is worth anything on your task.
6. Fit {{eq:coverage-grows}} to your coverage curve. Solve for the effective number
   of independent samples. Compare it with $n$.

**Establish the verifier**

7. Say what kind of verifier you have: executable (code you can run), learned (a
   trained model), or the model itself. If it is executable, estimate how many
   defects slip through undetected. Do this by introducing three kinds of defect
   your tests were not written to catch.
8. Measure its pairwise ranking accuracy — how often it ranks a correct sample above
   an incorrect one — on a pool with both. That number tells you whether to use
   voting, weighted voting or argmax.
9. If you have a reflection loop, measure how often the critic accepts and rejects
   answers, **split by whether the system was right**. Report the two rows
   separately.
10. Estimate your lucky-chain rate {{eq:lucky-chain}} by grading 200 solutions both
    ways (by final answer and by each step). That number is what process supervision
    is worth to you.

**Establish the budget**

11. Work out the marginal value of one more sample {{eq:marginal-value-of-a-sample}}
    at your current $n$ for three difficulty bands (easy, medium, hard). Say where
    the money should go.
12. If your task has an answer you can check, compare the cost of early stopping
    with your current allocation, which spends the same on every problem.
13. If you use a tool, measure $p_e$, $p_t$ and $p_r$ and compute $k^{*}$. Count how
    many boundary crossings (hand-offs to the tool) each request makes.
14. Report reasoning tokens as a share of output tokens, and the cost that follows.
    Use {{part:15}}'s decode economics.

**State the plan**

15. One page: what you will change, how many points you expect it to gain, and
    which measurement above backs up each claim. **Every number must trace back to
    an equation or to a measurement you took.**

## Challenge problems

**A. The identifiability problem.** {{eq:gap-is-not-identifiable}} shows that the
overall gap between original and reworded questions cannot tell contamination apart
from form-fitting (a model fitted to the question format). Design a statistic that
can. Use the structure of individual items, with no access to training data. Test it
against {{ch:rsn-benchmarks}}'s second listing.

**B. A selector that does not get worse.** As $n$ grows, both majority voting and
verifier-argmax end up picking whatever a proxy (a stand-in score) likes best
({{eq:vote-converges-to-mode}}, {{eq:argmax-extreme-value}}). Build a selection rule
with voting's floor (its safe worst case) and argmax's ceiling (its best case). Or
argue that you cannot have both.

**C. Decorrelating a critic.** {{eq:recoverable-mass}} says a loop's value depends on
error covariance — whether critic and solver fail on the same problems — not on how
accurate the critic is. From one base model, build two critics whose errors are
measurably less tied to the solver's errors than the self-check critic's are.
Measure the gain.

**D. Specification completeness as a training signal.** {{ch:rsn-tool-assisted}}
shows that the specification is the ceiling. Design a training signal that rewards
*completeness*, not just passing a given specification. Say how you would evaluate it
without a list of the true defects.

**E. Predicting where reflection helps.** {{eq:reflection-is-voting}} holds when
recognising a right answer and generating one are the same computation. Find a
property of a task, one you can measure, that predicts which side of that line the
task falls on. Check it on three tasks.

**F. The reliability gap, measured.** Take one family of tasks. Measure the
benchmark score and real production performance under matched conditions. Split the
difference into the four contributions that {{sec:7-internal-mechanics}} of
{{ch:rsn-benchmarks}} names. Nobody has published this yet, and it is the most useful
thing in this part to do.

## Interview preparation

Practise these until you explain the mechanism first, before you name the technique.

1. What do intermediate tokens give a transformer that a bigger transformer cannot?
2. A model is right 95% of the time per step. What is its accuracy over 30 steps,
   and what does that mean for how you design the system?
3. A paper reports pass@100 of 80% (at least one of 100 tries is right 80% of the
   time). What have you learned about the system you would actually deploy?
4. Two models have the same benchmark accuracy. One gains from self-consistency and
   one does not. What is different?
5. Why does a better verifier become *more* valuable as the sample budget grows?
6. How can a policy that knows nothing about difficulty beat one that knows every
   problem's difficulty exactly?
7. Why does picking the highest-scoring sample get *worse* as you take more samples?
8. Two critics have the same accuracy. One improves your loop and one does not. What
   is different, and how do you measure it?
9. One paper reports large gains from self-refinement and another reports none. How
   can both be right?
10. When is outcome supervision better than process supervision — not just cheaper?
11. You double your budget for outcome labels and accuracy does not move. What is
    wrong?
12. When does adding a calculator make a model worse at arithmetic?
13. Your agent passes its tests on every task but still ships bugs. What do you
    measure first?
14. One model scores 72 and another 70 on the same benchmark. What can you conclude?
15. Why does running more trials per item not reduce the uncertainty when you compare
    two models on a benchmark?
16. How would you measure contamination without access to anyone's training data —
    and what would that measurement fail to tell you?
