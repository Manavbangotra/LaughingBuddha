---
id: part-27-intro
status: draft
---

## What this part is for

{{part:26}} asked what happens when somebody wants the system to fail. This part asks what
happens when nobody does, and it fails anyway. It might fail unfairly, or in ways nobody can
explain. It might break the law. Or a person might sign off on it, and the signature might mean
nothing.

**Responsible AI is treated here as an engineering subject with measurable properties, not as a
values statement.** Each chapter takes a duty that is usually written in words: be fair, be
explainable, respect privacy, comply with the rules, keep a human in the loop. Then it asks three
things. What quantity does that duty name? What *instrument* (a metric, a tool or a test)
measures that quantity? And what does the instrument's guarantee actually cover?

The answers are always narrower than the words. That is not because the instruments are bad. It
is because each one answers a clear, well-defined question that sits *next to* the one being
asked. Think of a thermometer used to answer "is the patient well?". It gives a precise reading,
but of something else.

> **The rule adopted for this part: name the question the instrument answers, and put it next to
> the number.** An *attribution* (a score for how much each input pushed the output) is not a
> *counterfactual* (what would happen if you changed that input). A *local surrogate* (a simple
> model that copies the real one near one point) is only good near that point. An *epsilon* (the
> privacy budget in differential privacy) is decoration unless someone has added up every use of
> the data. A signature proves who signed, not how the system behaves. A human reviewer is not a
> control until four conditions hold. Every chapter states the gap clearly and puts a price on
> it.

## Where the numbers land

Here are the headline numbers. Each is explained in the chapter named beside it.

| what | number | chapter |
|---|---|---|
| PPV at a shared threshold, 34% against 13% base rate | **0.740** vs **0.453** | {{ch:rai-bias}} |
| True-positive gap when equal PPV is enforced instead | **0.386** | {{ch:rai-bias}} |
| Criterion violation at equal base rates, then a 0.32 gap | **0** then **0.639** | {{ch:rai-bias}} |
| Disparity share with no model-side remedy | **$31\%$** | {{ch:rai-bias}} |
| Return per unit effort, threshold against data collection | **0.375** vs **0.020** | {{ch:rai-bias}} |
| Token cost and context for a Burmese user | **4.63×** and **0.22×** | {{ch:rai-bias}} |
| Attribution against intervention effect at high correlation | **0.211** vs **0.012** | {{ch:rai-interpretability}} |
| Local surrogate fit at the point, then at distance 0.5 | **0.99** then **0.24** | {{ch:rai-interpretability}} |
| Share of the decision a generated explanation accounts for | **$36\%$** | {{ch:rai-interpretability}} |
| Unfaithfulness found by reading, then by a swapped re-run | **$4\%$** then **$62\%$** | {{ch:rai-interpretability}} |
| Value of a confident unfaithful explanation | **−0.62** | {{ch:rai-interpretability}} |
| Posterior shift at epsilon 1, then epsilon 8 | **2.7×** then **2,981×** | {{ch:rai-privacy}} |
| Epsilon counted against epsilon actually spent | **0.5** vs **8,833.6** | {{ch:rai-privacy}} |
| Deletion completeness: nine destinations, then with weights | **0.3231** then **0** | {{ch:rai-privacy}} |
| Cost to remove one record from the weights, per request | **$1,400,000** | {{ch:rai-privacy}} |
| Three-year compliance cost, minimal against high risk | **$36,000** vs **$1,640,000** | {{ch:rai-regulation}} |
| The step from limited to high risk | **$1,473,000**, **19 weeks** | {{ch:rai-regulation}} |
| What designing below the tier boundary is worth | **$717,000** | {{ch:rai-regulation}} |
| Conformity evidence already produced by good engineering | **$62\%$** | {{ch:rai-regulation}} |
| Critical facts unrecoverable rather than expensive | **5 of 6** | {{ch:rai-regulation}} |
| Tasks where the team beats its better member | **2 of 5** | {{ch:rai-oversight}} |
| Model accuracy above which a fixed reviewer nets negative | **0.921** | {{ch:rai-oversight}} |
| Confidence per accuracy point: sources against a wrong explanation | **4.5** vs **115.4** | {{ch:rai-oversight}} |
| Complete verification of one item, against the budget | **16.0 min** vs **90 s** | {{ch:rai-oversight}} |
| Cost of rejecting against approving, to the reviewer | **79×** | {{ch:rai-oversight}} |
| Certainty a reviewer needs before saying no | **$94\%$** | {{ch:rai-oversight}} |

## The organising idea

**Every chapter finds a well-posed instrument answering a question adjacent to the one asked.**

{{part:26}}'s controls were correct but aimed at the wrong thing. This part's *measurements*
are correct but answer the wrong question. That is harder to notice, because the number itself
is right.

```text
   CHAPTER                  THE INSTRUMENT ANSWERS      THE QUESTION ASKED WAS
   ──────────────────────   ─────────────────────────   ────────────────────────────
   228 bias and fairness    is this classifier fair     is this outcome fair
   229 interpretability     what did the model use      what should the user change
   230 privacy              how much can be inferred    is the record gone
   231 regulation           which tier applies          is this system acceptable
   232 human oversight      did a human see it          did seeing it change anything
```

Read the right-hand column. Each is the question a user, a regulator or a manager is actually
asking. In each case, the standard instrument gives back a defensible number about something
else. **The failure is not measurement error. It is a category difference between the quantity
measured and the quantity that matters.** No amount of precision in the left-hand column closes
it. Weighing a parcel very precisely still does not tell you what is inside.

## The three through-lines

Three ideas run through all five chapters.

**First: the constraint is upstream of the model, every time.** "Upstream" means earlier in the
process: in the data, the design choices or the setup, before the model is trained or used.

| Chapter | Where the search for a fix goes | Where the constraint is |
|---|---|---|
| {{ch:rai-bias}} | a fairness-aware classifier | base rates, annotation, the tokenizer |
| {{ch:rai-interpretability}} | a better attribution method | the question the method answers |
| {{ch:rai-privacy}} | DP, deletion pipelines, filters | whether the data was in the training set |
| {{ch:rai-regulation}} | a compliance programme | the classification, and when the record was written |
| {{ch:rai-oversight}} | a stricter review gate | what the reviewer sees, and what saying no costs them |

**In every row the downstream instrument partly works, but the upstream decision fully decides
the outcome.** And the upstream decision is cheap at the moment you make it. Afterwards it
cannot be undone.

**Second: three of the four gaps are closed by a second measurement, not a better one.** You do
not need a sharper tool. You need to measure something else as well.

{{ch:rai-interpretability}}'s unfaithful explanations (ones that do not match what really drove
the decision) are caught **62%** of the time by re-running with the input order swapped. They
are caught only **4%** of the time by reading them. {{ch:rai-privacy}}'s real epsilon shows up
only when you meter the hyperparameter sweeps and dashboards too. Then it is **8,833.6**,
against a reported **0.5**. {{ch:rai-oversight}}'s value of a reviewer shows up only from a
*blind re-adjudication*: having cases judged again by someone who cannot see the first answer.
That gives you catch and override rates. In each case the missing number costs an afternoon of
work, and nobody has it.

**Third: an artefact that raises confidence is not thereby an artefact that raises accuracy —
and the two can move in opposite directions.** Something that makes people *feel* surer does not
make them *more often right*.

This is the part's sharpest result, and it appears twice. {{ch:rai-interpretability}} puts the
value of a confident but unfaithful explanation at **−0.62**. That is twice as bad as saying
nothing. {{ch:rai-oversight}} measures the same thing on a human. A plausible but wrong
explanation raises reviewer confidence from **0.54 to 0.78**, while the catch rate drops to
**0.19**. That is **115.4** points of confidence for every point of accuracy. Handing over the
source documents instead gives **4.5**.

**The artefact everyone reaches for to make oversight meaningful is the one that measurably
makes it worse.** It is like a confident-sounding sat-nav: the calmer its voice, the less you
check the road signs.

## What this part does not settle

**No regulatory instrument is cited.** The legal frameworks in use are not arXiv preprints. So,
under this book's rule that every source must be checkable, they are left out.
{{ch:rai-regulation}} deals with the *shape* they have in common: risk tiers, obligations,
conformity assessment and evidence recorded at the time. It says clearly that it is not an
interpretation of any law.

**The fairness criterion is never chosen here.**
{{eq:three-fairness-criteria-cannot-hold-together}} turns the argument into a decision, but it
does not make the decision. Which harm the application is trying to avoid is a product question.
This part only insists that you state your choice and publish how the other criteria are broken.

**Oversight's value on out-of-distribution failure is unmeasured.** An *out-of-distribution*
failure is a mistake on a kind of case the model was never tested on. Everything in
{{ch:rai-oversight}} prices a reviewer against accuracy on the usual, tested kind of case. On a
good model, that always recommends removing the reviewer. Yet the errors that matter most are
the ones that measure does not contain. That gap is named here, not closed.

**And the correlation assumptions lean the same way as {{part:26}}'s.** Several results multiply
numbers together as if they were independent. Deletion completeness multiplies the success rates
of each place the data went. The oversight result multiplies four scores. The epsilon total
assumes the counted queries are the only queries. Each correction to these assumptions makes the
picture worse, not better.

## How to read this part

Read {{ch:rai-bias}} first, even if fairness is not your problem.
{{eq:three-fairness-criteria-cannot-hold-together}} is the cleanest example in the book of a
theorem that ends an argument by turning it into a decision. The same move works in the other
four chapters.

If someone is asking you for a compliance package this quarter, read {{ch:rai-regulation}} and
{{ch:rai-privacy}} together. Start with the records made at the time. The **5 of 6** facts that
cannot be recovered later are the only part of the work that expires.

If "a human reviews the output" is written anywhere in a design document, {{ch:rai-oversight}}
is your chapter. It asks for four numbers: model accuracy, the human's accuracy alone, catch
rate and override rate. Getting them is an afternoon of work that almost no team has done.

And if you take one thing from the part: **the upstream decision is cheap now and unrecoverable
later**. That holds in all five chapters, for five unrelated reasons.
