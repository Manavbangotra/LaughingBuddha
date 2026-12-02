---
id: part-04-assessment
status: final
---

## Knowledge Check

Answer these without looking anything up. Each question ends with the chapter
where you can find the answer.

**Foundations**

1. State the no-free-lunch result precisely. Then say what it does *not* tell
   you about choosing an algorithm. ({{ch:ml-what-it-is}})

2. A model gets zero errors on its training data. What does that tell you about
   its *generalisation* — how well it will do on new data it has never seen?
   ({{ch:ml-what-it-is}})

3. Why is `inv(X.T @ X) @ X.T @ y` the wrong way to fit linear regression? What
   should you write instead? Put a number on how badly it fails.
   ({{ch:ml-linear-regression}})

4. Your data has *multicollinearity* — some features are almost copies of each
   other — with VIF (the variance inflation factor) above 200. When is this
   fatal? When does it not matter at all? ({{ch:ml-linear-regression}})

5. You apply both ridge and lasso to a dataset. Five of the sixty features truly
   predict the target, with large coefficients. The rest do not. Predict which
   method wins, and explain how it wins. ({{ch:ml-linear-regression}})

6. Cross-entropy is not a design choice someone happened to make. What is it?
   ({{ch:ml-logistic}})

7. In the logistic gradient $\mat{X}\T(\vec{p}-\vec{y})/N$, a factor cancelled
   out during the derivation. Which factor? Where did each half come from? What
   would go wrong if it did not cancel? ({{ch:ml-logistic}})

8. Your logistic regression gives a convergence warning, and its coefficients
   have size around $10^{4}$. Give two possible causes, most likely first. Then
   give the one-line fix for the harmless one. ({{ch:ml-logistic}})

**Evaluation**

9. Write the bias-variance-noise decomposition, which splits error into three
   parts. Say which part more data reduces. ({{ch:ml-metrics}})

10. A learning curve shows training error and validation error meeting at 0.31.
    The irreducible noise (the error no model can remove) is 0.09. What do you
    do next? What would be a waste of money? ({{ch:ml-metrics}})

11. Two models have the same ROC-AUC, so they rank cases equally well. One has
    ECE 0.004 and the other 0.25. (ECE, the expected calibration error,
    measures how far the predicted probabilities are from the true rates.) Name
    two later uses that still work with the second model, and two that break.
    ({{ch:ml-metrics}})

12. A team tried 400 configurations and picked the best one using a single
    validation split. Explain why you should trust their result *less*, not
    more. Give the rough size of the effect. ({{ch:ml-metrics}})

13. People usually call nested cross-validation unbiased. In which direction is
    it actually biased, and why? ({{ch:ml-metrics}})

**Algorithms**

14. Give the curse of dimensionality as a number-based statement. Then explain
    why 1536-dimensional embeddings still work well as a space for k-nearest
    neighbours. ({{ch:ml-knn-nb}})

15. Naive Bayes outputs a probability of 0.99999 on a problem where it is right
    only 81% of the time. Explain how this happens. Say what it costs you, and
    what it does not cost you. ({{ch:ml-knn-nb}})

16. Why can setting `min_impurity_decrease=0.01` wreck a decision tree? What
    should you do instead? ({{ch:ml-trees}})

17. `feature_importances_` ranks `customer_id` as the most important feature.
    What has gone wrong, and what should you use instead? ({{ch:ml-trees}})

18. Write the variance of an average of $B$ correlated estimators (models whose
    errors move together). Point to the term that adding more trees cannot
    reduce. ({{ch:ml-forests}})

19. Bagging needs deep trees. Boosting needs shallow ones. Give a one-sentence
    reason for each. ({{ch:ml-forests}}, {{ch:ml-boosting}})

20. Out-of-bag error and 5-fold cross-validation both come out higher than the
    held-out score. Give a separate reason for each. ({{ch:ml-forests}})

21. In what sense is gradient boosting a form of gradient descent? Be exact
    about what plays the role of the parameter and what plays the role of the
    step. ({{ch:ml-boosting}})

22. A boosted model uses `max_depth=1`, so every tree is a single split. What
    kind of function can the whole ensemble represent? What can it never
    represent? ({{ch:ml-boosting}})

23. Why does early stopping on log loss stop sooner than early stopping on AUC?
    What does that tell you about what the extra rounds were doing?
    ({{ch:ml-boosting}})

24. An SVM's $\ell_2$ penalty is not just a regularisation term added on top of
    an objective. What is it really? ({{ch:ml-svm}})

25. Explain the kernel trick in three sentences. Say what makes it complete,
    not just convenient. ({{ch:ml-svm}})

26. Why can k-means never separate two long, thin, parallel bands of points?
    Answer using the equation. ({{ch:ml-clustering}})

27. On two interlocking crescent shapes, the silhouette score prefers k-means'
    answer to DBSCAN's. But DBSCAN's answer is the correct one. Explain why, and
    state the general lesson. ({{ch:ml-clustering}})

28. PCA keeps 99% of the variance, yet your model gets worse. Explain how that
    can happen. Name the supervised alternative, which uses the labels.
    ({{ch:ml-pca}})

29. When is it safe to write "PC3 represents customer affluence"? How would you
    check? ({{ch:ml-pca}})

30. An anomaly detector has ROC-AUC 0.97, and anomalies make up 0.1% of the
    data. Why does that score tell you almost nothing? Which two numbers would
    you ask for instead? ({{ch:ml-anomaly}})

## Practical Assignment

**Build a complete pipeline for tabular data. Back up every choice with a
measurement.**

Use a dataset of your own. It needs at least 5,000 rows, a binary target (a
yes/no answer to predict), and a mix of numeric and categorical (category-type)
features. If you have none, use a public one: the UCI Adult income dataset, the
Give Me Some Credit dataset, or the Telco churn dataset.

**What you hand in: one notebook or script, and a one-page written summary.**

*Part 1 — the honest baseline.*

1. Before you touch anything, split the data three ways: train, validation and
   test. Write down what you split on — the date, the entity, or whatever
   grouping makes the split honest ({{ch:ds-leakage}}). Say why a random split
   would or would not have been acceptable.
2. Report the majority-class rate — the score you get by always guessing the
   most common answer. Every model must beat this number.
3. Fit logistic regression with default settings. Report PR-AUC, ROC-AUC, ECE
   and precision at the top decile (the top 10% of scores). That is four
   numbers, not one.

*Part 2 — the comparison.*

4. Fit each of these models, tune them on the validation set only, and report
   the same four metrics: a regularised linear model, k-NN, a single tree, a
   random forest, and gradient boosting.
5. Draw the learning curve for the two best models. Using that evidence, say
   whether more data would help.
6. For every model, report the wall-clock fit time (real time taken to train)
   and the time per prediction. Say which model you would actually deploy, and
   why. If it is not the most accurate one, say so plainly.

*Part 3 — the parts people skip.*

7. For your best model, compute permutation importance on the validation set.
   Compare it with the built-in `feature_importances_`. Explain any
   disagreement ({{ch:ml-trees}}).
8. Draw a reliability diagram with binomial error bars. It shows whether
   predicted probabilities match real rates. If your model is miscalibrated,
   fix it with temperature scaling or isotonic regression. Show that accuracy
   does not change.
9. State what a false positive and a false negative cost, in your problem's own
   units (money, time, and so on). Derive the best threshold from those costs.
   Report how much the 0.5 default costs compared with it ({{ch:ml-logistic}}).
10. Touch the test set exactly once, at the very end. Report the gap between
    your validation and test numbers. If the gap is large, say what you think
    caused it.

*Part 4 — the write-up.*

One page. Cover what you built, what you measured, which choice surprised you,
and one thing you would do differently with another week. Include at least one
plot and at most three.

**Marking yourself honestly:** you pass if a colleague could read your summary
and reach the same decision without rerunning anything. Every claim must also
trace back to a number in the notebook.

## Advanced Challenge

**Reproduce the tabular-data question from {{ch:ml-boosting}}, and take a
position on it.**

{{cite:grinsztajn2022}} names three reasons why tree-based models beat others
on tabular data. Trees are not thrown off by useless features. They are not
affected by rotating the features. And they can fit irregular, jagged target
functions. {{cite:hollmann2025}} reports a tabular foundation model that beats
tuned ensembles below roughly ten thousand rows.

Design and run an experiment that tests these three reasons one at a time. Do
not just run an end-to-end benchmark.

1. **Useless features.** Pick a dataset where boosting and a neural network
   score about the same. Add $k$ columns of pure noise, for $k \in \{0, 10, 50, 200\}$.
   Plot both models' accuracy against $k$, the number of noise columns. Does the gap
   grow, as the first reason predicts?

2. **Rotation.** Apply a random orthogonal rotation to the feature matrix. This
   loses no information, but it makes the axes meaningless. Measure both models
   before and after. {{ch:ml-trees}} found a seventeen-fold rise in error for a
   single tree on a rotated diagonal boundary. How much of that does an
   ensemble win back?

3. **Irregular targets.** Build two synthetic targets with the same
   signal-to-noise ratio. Make one smooth. Make the other full of sharp
   thresholds and sudden jumps. Predict which model wins on each before you run
   it. Then run it.

4. **The sample-size axis.** Repeat your best experiment at $N \in \{200, 1000,
   5000, 20000\}$ rows. Find the crossover point, if there is one.

5. **Take a position.** In 500 words, say what you now believe about when to use
   gradient boosting on tabular data in 2026. Say what evidence would change
   your mind. Keep what you measured separate from what you are guessing beyond
   your data.

**Stretch:** install a tabular foundation model and add it to your comparison
on data under 10,000 rows. If you do, report its limits — maximum rows, columns
and classes. Those limits are part of the answer.

## Interview Preparation

These are questions people really get asked, with what a strong answer
contains.

**"Walk me through how you would approach a new tabular classification
problem."**

A strong answer is a sequence of steps, not a list of algorithms. First, set up
an honest split. State the majority-class baseline. Fit logistic regression
before anything else. Then move to gradient boosting. Tune on validation only.
Pick a metric based on what each kind of error costs. Check calibration. Touch
the test set once. Naming the baseline first is what marks out someone who has
done the work from someone who has only read about models.

**"Explain the bias-variance trade-off."**

Give the decomposition. Then say what each term responds to. Model capacity
(how flexible it is) affects both bias and variance. More data affects variance
only. The follow-up is almost always "so would more data help here?" The answer
is a learning curve, not an opinion. If you want to show depth, mention that
the classic U-shaped curve does not describe modern deep networks. But do not
lead with that.

**"When would you use a random forest over gradient boosting?"**

Use a forest when you need a result today with no tuning. Use it when you want
free validation from out-of-bag error. Use it when the data is small enough that
boosting's extra flexibility becomes a risk. Use it when you need to spread the
work across many machines. Then add the honest part: at medium and large scale
on tabular data, tuned boosting usually wins. So the real question is what you
are giving up in exchange.

**"Your model has 99% accuracy. Are you happy?"**

The expected answer is "what is the base rate?" — how common is each class? A
strong answer goes further. Which errors cost what? What is the precision at
the threshold you will use? Is the model calibrated? If the interviewer says
"1% positive", the right reply is that the model may be doing nothing at all.
Always guessing "negative" would already score 99%.

**"How do you know your model is not overfitting?"**

Weak answer: "I used cross-validation." Strong answer covers four things: a test
set nobody touched, how many configurations you tried, the gap between
validation and test, and — if the search was wide and the data small — nested
cross-validation. Add the caveat that nested CV is conservative (it slightly
underrates the model), not unbiased.

**"Explain regularisation to a non-technical stakeholder."**

The best short version is about memorising versus learning. A model with enough
freedom will memorise the training data, noise and all. Regularisation is how
you stop it doing that. Then be ready with the technical version — the penalty
term, and $\lambda$ chosen by cross-validation — because they will ask.

**"What is the kernel trick?"**

The dual form of the problem only needs inner products between data points. A
kernel computes an inner product in a space you never actually build. The RBF
kernel's space has infinitely many dimensions, yet it costs only one
exponential to compute. If you can also explain *why nothing is lost* — the
representer theorem, which says the solution always lies in the span of the
training data — your answer will stand out.

**"How would you detect fraud with no labels?"**

Name the three problem types and pick the right one. Then: use an isolation
forest by default, because it scales and needs no distance calculations. Output
scores rather than guessing a contamination rate. Measure with PR-AUC and
precision@$k$, not accuracy or ROC-AUC. Set the threshold by how many alerts an
analyst can actually review. Also say you would rather have labels. With labels
it becomes imbalanced classification, and boosting beats everything here. That
shows you know when not to use the fancy method.

**"Your model works in validation and fails in production. What happened?"**

Have a ranked list ready. Leakage in the training features. A split that was
not honest for this data. Distribution drift — the real-world data changed. A
training/serving skew, where preprocessing differs between training and live
use. And selection optimism from having tried many configurations. The order
matters more than the length. Put leakage first, because it is the most common
and the most embarrassing.

**"Which is better, PCA or feature selection?"**

The trap is picking one. The right reply separates the cases. Use PCA for
compression, removing correlation between features, and visualisation. Use
feature selection when only a few features truly matter, or when you need to
explain the model. Use neither if you have labels and want to find what
predicts the target — use the labels. Mention that PCA maximises variance, and
variance is not the same as importance. Give the counterexample if asked.

**Two questions worth preparing. They are asked less often, but they set
strong candidates apart:**

*"Why is your metric the right one?"* — most candidates never justify their
metric.

*"What did you decide not to do?"* — knowing what to leave out is the rarer
skill. A good answer names a technique, says why it was not worth its
complexity, and says when you would look at it again.
