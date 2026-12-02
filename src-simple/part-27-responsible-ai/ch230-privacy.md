---
id: rai-privacy
number: 230
part: XXVII
tier: full
status: draft
requires: [extraction-risk-does-not-vanish-at-one-occurrence, most-leaks-are-inference-time-not-memorised,
           derived-copies-multiply-contradiction, reproducibility-is-a-product-over-artefacts]
provides: [privacy-budget-composes-across-queries, epsilon-bounds-the-posterior-shift,
           deletion-is-a-product-over-derived-artefacts, copyright-exposure-is-the-memorisation-rate]
citations: [abadi2016dpsgd, shokri2017membership, carlini2021extracting, gebru2021datasheets]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say what an *epsilon* (written ε) actually limits. Epsilon is the single number that sets how
  strong a privacy guarantee is. You will also turn it into a *posterior shift*: how far an
  attacker's belief about you can move. That is a form a non-specialist can read.
- Work out how a privacy budget adds up across many queries. You will also spot the "spenders"
  that nobody counts.
- Put a price, in lost accuracy, on each value of epsilon. You will find the part of the curve
  where a stronger guarantee is cheap.
- Compute *deletion completeness*, the chance that a deleted record is really gone everywhere,
  as a product over all the copies the data produced. You will find the one place that has no
  delete operation at all.
- Put a price on the alternatives to retraining a model.
- Show that the risk of a model copying protected (copyrighted) text is the same memorisation
  rate you already computed for secrets.

## 2. Why This Matters

Privacy has one formal tool for measuring it. That tool has a setting, a single number. And
people often report the tool without the number.

The number is called epsilon (ε). It limits how much an attacker's *odds* about any one person
can grow after seeing what the system produces. "Odds" here means the chance something is true
compared with the chance it is false. The limit works by multiplication. At **ε = 1** the odds
can grow by at most **2.7×**. At **ε = 8** they can grow by up to **2,981×**
({{eq:epsilon-bounds-the-posterior-shift}}). Read that in practice. At ε = 8, an attacker who
first gave a **1%** chance that you were in the dataset is allowed to end up at **97%**. In plain
words: a guess that started as a long shot can become close to certain.

And the budget adds up. Each question asked of the data uses some of it. Twenty queries at
ε = 0.5 each give a total of **17.2** under *advanced composition* (a careful way of adding up
privacy cost) ({{eq:privacy-budget-composes-across-queries}}). That is an odds ratio of
**10^7.5**, roughly thirty million. Worse, the bookkeeping is usually incomplete. Teams count the
production training run at **0.5**. Meanwhile the tuning sweeps, ablations, audits, analyst
queries and dashboards spend **8,833.6**. That is a factor of **17,667** between what was counted
and what was spent.

Deletion has the same "everything must work" problem, with a harsher ending. A record copies
itself into many places. Across nine places that support deletion, the chance it is gone from
all of them is **0.3231**, about one in three. Add a copy sent to a partner, and it falls to
**0.2617**. Add the model weights (the learned numbers inside the model), and it is **exactly
zero** ({{eq:deletion-is-a-product-over-derived-artefacts}}). That is because no step in the
pipeline can remove one training example from a trained model. Retraining per request costs **$1,400,000**; annually batched, **$22.58** and up to a year of latency.
In plain words: retraining for every single deletion is absurdly expensive, and the cheap
version makes people wait up to a year.

Copyright is a different question, but you measure it the same way. The chance that a model
repeats a protected passage word for word is computed exactly as {{ch:sec-data-leakage}}
computed the chance of pulling out a secret. A unique code snippet that appears once in the
training data comes out at **0.582** ({{eq:copyright-exposure-is-the-memorisation-rate}}). That
is better than a coin flip.

## 3. Prerequisites

This chapter builds on four results from earlier chapters and one paper.

{{eq:extraction-risk-does-not-vanish-at-one-occurrence}} from {{ch:sec-data-leakage}} is the
mechanism this chapter's second half re-uses. A model can memorise something it saw only once.
The same memorisation that lets an attacker recover a secret also lets the model repeat a
paragraph.

{{eq:most-leaks-are-inference-time-not-memorised}} from the same chapter explains why the
retrieval-only option in {{sec:9-practical-example}} is a trade, not a fix. *Inference time*
means when the model is answering, not when it is learning. Retrieval-only moves the exposure
to that stage. It does not remove it.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} and
{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} are the two
results the deletion listing combines. The first says data spreads into copies that nobody has
listed. The second says that when everything must succeed, you multiply the chances together.

{{cite:gebru2021datasheets}} proposed a "recommended uses" field in a dataset's documentation.
That field is exactly what the licence half of this chapter needs. Almost no *corpus* (a large
collection of training text) has it filled in.

## 4. Intuitive Explanation

There is one formal privacy tool. It has a setting. And the setting is often left out when
people claim their system is private.

The tool is *differential privacy* (DP). It limits how much an attacker's beliefs about any one
person can change after seeing the output. Formally, it is a limit on likelihood ratios: how
much more likely an output becomes with your data in rather than out. Usefully, you can read it
as a limit on odds.

At ε = 1, the limit is 2.7×. At ε = 3, 20×. At ε = 8, 2,981×.

Now turn that into something a non-specialist can read. Picture an attacker who believed there
was a 1% chance you were in the training set. After seeing the model, they are allowed to
believe:
at ε = 1, up to 2.7%. At ε = 3, up to 17%. At ε = 8, up to 97%.

In plain words: at ε = 1 the attacker barely learns anything. At ε = 8 the attacker can go from
"probably not" to "almost certainly yes".

**Epsilon 8 is a real guarantee and it is not the guarantee the word "private" suggests.** It is
also where a lot of deployed work sits. The reason is the second table, on accuracy, which you
will meet shortly.

Then there is *composition*: how the privacy cost adds up over many uses. This is
{{cite:abadi2016dpsgd}}'s central bookkeeping concern, and the reason that paper exists. Every
query against the data spends some budget. Twenty queries at ε = 0.5 each give a basic total of
10.0. They give an advanced-composition total of 17.2. Advanced composition is a smarter method,
much better than simply adding up when there are many queries. That is why it was developed.

But the total still grows, and nothing ever makes it shrink. Think of a phone data plan with no
monthly reset: every use eats into it, forever. **A dataset's privacy guarantee is the guarantee
after everything anyone has ever run on it.**

That sets up the practical failure. It is the one that breaks most deployed guarantees. Ask a
simple question: who spends the budget?

The production training run: one query at ε = 0.5. Planned and counted.

A *hyperparameter sweep* (trying many training settings to find the best one): forty runs
against the same data. Usually not counted. An *ablation study* (removing parts to see what
matters): twelve. A fairness audit split by subgroup: eight. An analyst's exploratory queries:
sixty at ε = 0.1. A dashboard refreshed hourly: 8,760 a year at ε = 0.01.

The accounted budget is 0.5. The spent budget is 8,833.6.

A factor of **17,667**.

Every one of those queries touched the same data, and every one leaked a little. **A privacy
budget that only counts the training run is not an accounting, it is a label.** In plain words:
it is like tracking only your rent and calling it your monthly spending.

This is not just carelessness either. Spending the budget does not feel like spending anything.
A hyperparameter sweep feels like engineering work. An analyst's query feels like analysis. A
dashboard is just a dashboard. None of them is labelled as a privacy cost. None of the tools
that run them has an accountant attached. And the person who published the epsilon was not in
the room for any of them.

The *utility* side, meaning how useful the model stays, is the other half of the decision. At
ε = 1 the model keeps 79% of the accuracy it would have without privacy. At ε = 3, 91%. At
ε = 8, 99%. Training costs about 2.4× as much at every setting. That is because DP training
clips (caps) the gradient of every single example, and that extra work is not free.

Look at where the curve is steep. Going from ε = 8 to ε = 3, you give up 8 points of relative
accuracy. In return the limit gets 148 times tighter. Going from ε = 3 to ε = 1, you give up 12
more points for another 20-fold tightening.

**The cheap part of the curve is between weak and moderate.** In plain words: the first step
toward real privacy costs little; the last step costs a lot. That is worth knowing before anyone
argues about whether ε = 1 is achievable.

There is also a specific reason to pay for any of this. It comes from {{ch:sec-data-leakage}}.
{{cite:shokri2017membership}} built an attack that asks one question: was this record in the
training set? For a hospital discharge list or a customer roster, **membership is itself the
sensitive fact**. Just being on the list reveals something private. No control over the
*content* of answers reaches that. Differential privacy is the only mechanism that does. That is
an argument for protecting a specific class of data, not everything.

Now deletion. It is the other half of privacy in practice, and it is a *conjunction* problem: a
problem where every part must succeed at once.

A deletion request means the record is gone. Gone from the source store, the index, the
*embeddings* (number lists that represent the text), the summary cache, the answer cache, the
conversation histories, the application logs, the analytics warehouse, the backups, any partner
export — and the model weights.

Eleven destinations. Nine have a delete operation. The marginal cost is $0.78 per request. The
longest wait is 35 days, because backups rotate on that cycle.

Now the completeness. Deletion succeeds at each destination somewhere between 70% and 99.9% of
the time. Pipelines fail, jobs miss rows, a warehouse partition was already archived. The record
is gone only if every one succeeded. So you multiply the chances together.

Across the nine deletable destinations: 0.3231. Including the partner export: 0.2617.

Including the weights: **exactly zero.**

In plain words: multiply many numbers that are each "mostly yes" and you get "probably not".
Multiply by one zero and you get zero.

Nine of the eleven per-destination failures are not bugs, and that is worth saying before the
conclusion. A backup taken before the request cannot be edited without breaking its integrity.
An analytics partition may have been combined into totals so that no single person can be picked
out any more. A partner export left your control on purpose. These are built-in properties of
the destinations, not defects. That is why they do not improve when engineers work on them.

That last number, zero, is the honest one. It is not the number teams report. They report the
first: nine pipelines, each with a delete, each mostly working. **The compliance claim is made
over the destinations that have a delete operation.** The one without a delete is left out of
the bookkeeping. It is not left out of the system.

What would it cost to remove a record from the weights? Retraining from scratch per request:
$1,400,000, six weeks. Batched quarterly: $90.32 per request, up to 90 days. Batched annually:
$22.58, up to 365 days.

Annual batching is affordable. But "up to a year" is not a deletion promise any regulation would
accept. *Machine unlearning*, which tries to make a trained model forget specific examples, is
the research direction. The guarantees it can give today are weaker than "the record is gone",
which is what the person asked for.

So the real decision happens earlier, before training. There are three alternatives to "train on
everything and delete elsewhere". Train only on data people agreed to share: keeps 71% of
capability. Use retrieval only, and never fine-tune on the data: keeps 83%. That moves the
exposure into {{ch:sec-data-leakage}}'s inference-time categories rather than removing it. Train
with DP at ε = 3: keeps 91%. That replaces a deletion promise with a formal limit. It is a
different kind of assurance, and for membership questions a stronger one.

Finally, copyright. It is usually filed next to privacy, but it is a different question.

Part of it is not technical at all. In the corpus modelled here, 48% is all-rights-reserved
material collected by crawling the web. Another 7% has unknown *provenance* (no record of where
it came from). That makes 55% with an unresolved legal obligation. No engineering control
settles that. A licensing decision does. And {{cite:gebru2021datasheets}}'s recommended-uses
field is the document that would have recorded it.

The part that *is* technical is reproduction, and here is the link worth remembering: **the
probability that a model reproduces a protected passage verbatim is computed exactly the way
{{ch:sec-data-leakage}} computed extraction of a secret.** Same mechanism, same arithmetic. A
unique code snippet appearing once: 0.582. A book paragraph appearing fourteen times: 0.463.

That is useful, because one measurement serves both programmes. A *canary* method (planting a
known marker string and checking whether the model repeats it) built for memorisation also
measures copyright exposure. Removing duplicate text reduces both. A filter that blocks
word-for-word output blocks both.

But the remedies split apart, and that is the closing point. Differential privacy scores 0.93 on
privacy and 0.44 on copyright. A limit on any *individual's* influence is not a limit on
repeating a passage that appears in many documents. Filtering by licence scores 0.62 on
copyright and 0.00 on privacy.

**Privacy and copyright share a mechanism and not a remedy.** Filing them together produces a
programme that half-fixes both.

## 5. Formal Explanation

**What epsilon bounds.** A mechanism (any process that takes data and produces output) $M$ is
$(\varepsilon, \delta)$-differentially private under the following condition. Take two
*adjacent* datasets $D, D'$, which differ by just one person. For any set of outputs $S$,
$\Pr[M(D) \in S] \le e^{\varepsilon}\Pr[M(D') \in S] + \delta$. In words: adding or removing one
person changes the chance of any outcome by at most a factor of e to the epsilon, plus a tiny
slack delta. By Bayes' rule, an attacker's posterior odds (their odds after seeing the output) on
any person's membership change by at most $e^{\varepsilon}$:

$$\frac{\Pr[\text{in} \mid M]}{\Pr[\text{out} \mid M}] \le e^{\varepsilon}\,\frac{\Pr[\text{in}]}{\Pr[\text{out}]}.$$

That is the practical reading. And it is a *limit*. The real shift is usually far smaller. The
guarantee describes what the system promises, not what an attacker actually achieves.

**Composition.** Suppose you run $k$ mechanisms one after another, each one
$(\varepsilon_0, \delta_0)$-DP. The basic rule says the total is $(k\varepsilon_0, k\delta_0)$:
you just add. Advanced composition gives
$\left(\sqrt{2k\ln(1/\delta')}\,\varepsilon_0 + k\varepsilon_0(e^{\varepsilon_0}-1),\;
k\delta_0 + \delta'\right)$. This is better when $k$ is large, but it still increases. There is
no way to undo it: budget once spent is never recovered.

**Deletion completeness.** Number the destinations by j. Each destination $j$ has a
deletion success rate $s_j$ and a chance $\sigma_j$ that it holds a copy at all. Completeness is
then $\prod_j [\sigma_j s_j + (1 -
\sigma_j)]$. Each factor is "the chance this destination ends up clean": either it held a copy
and deleted it, or it never held one. For a destination with no delete, $s_j = 0$ and the factor
shrinks to $1 - \sigma_j$. If any destination holds the record for certain and cannot delete,
completeness is exactly zero, however well every other pipeline works.

**Reproduction.** Take content that appears n times in training (its occurrence count $n$) with
distinctiveness $\delta$ (how unusual it is). The chance of reproducing it verbatim has the same
mathematical form as {{ch:sec-data-leakage}}'s extraction probability. It is scaled by how hard
that type of content is to coax out of the model. The two problems differ in *what the
recovered string is*. They do not differ in the mechanism that keeps it.

## 6. Mathematical Foundation

Epsilon as a limit on the posterior (the belief after seeing the output):

$$\text{odds}_{\text{post}} \le e^{\varepsilon}\,\text{odds}_{\text{prior}}, \qquad e^{1} = 2.7, \quad e^{8} = 2{,}981$$ (eq:epsilon-bounds-the-posterior-shift)

A **1%** prior may reach **2.7%** at $\varepsilon = 1$ and **97%** at $\varepsilon = 8$.

Composition, with no way to recover spent budget (the total only ever goes up as k grows):

$$\varepsilon_{\text{adv}}(k) = \sqrt{2k\ln(1/\delta')}\,\varepsilon_0 + k\varepsilon_0(e^{\varepsilon_0}-1), \qquad \frac{\partial \varepsilon_{\text{total}}}{\partial k} > 0$$ (eq:privacy-budget-composes-across-queries)

$k = 20$, $\varepsilon_0 = 0.5$: **17.2**. Counted spend **0.5**, actual spend **8,833.6**.

Deletion as a product with an *absorbing* factor, a factor that, once zero, forces the whole
product to zero:

$$C = \prod_j \left[\sigma_j s_j + (1-\sigma_j)\right], \qquad \exists j: \sigma_j = 1 \wedge s_j = 0 \Rightarrow C = 0$$ (eq:deletion-is-a-product-over-derived-artefacts)

**0.3231** over deletable destinations; **0.0000** including the weights.

And copyright as the memorisation rate. The terms are functions of occurrence count, of
distinctiveness, of model settings, and a constant for the content type:

$$\Pr[\text{verbatim reproduction}] = f(n)\,g(\delta)\,h(\theta)\,\kappa_{\text{type}}$$ (eq:copyright-exposure-is-the-memorisation-rate)

**0.582** for a unique code snippet at $n = 1$.

## 7. Internal Mechanics

Why is the privacy budget under-counted so reliably? Because spending it does not feel like
spending. A hyperparameter sweep is engineering work. An analyst's query is analysis. A
dashboard is a dashboard. None of them is labelled "privacy expenditure". None of the tools
that run them has an accountant attached.

That is the same structure as {{ch:ops-governance}}'s cost problem. Many people use a resource.
There is no meter where they use it. And the bookkeeping covers only the use somebody planned.
The remedy is the same too: put the meter where the spending happens. For DP, that means a query
interface that subtracts from a budget each time it is used. A training script that just reports
an epsilon is not enough. Think of a prepaid card that is charged at the till, rather than a
diary where you write down only the big purchases.

The deletion product has a mechanism worth separating from ordinary unreliable pipelines. Most
of the per-destination failures are not bugs. A backup taken before the request cannot be edited
without breaking its integrity. An analytics partition may have been aggregated so far that no
single person can be identified. A partner export left your control by design. **The failures
are structural properties of the destinations.** That is why engineering effort does not fix
them, and why the product never climbs to one.

The weights are a different kind of thing from all the others. Every other destination stores
the record itself. The weights store an *influence* of the record, spread across millions of
parameters, with no single spot to remove. That is why unlearning is genuinely hard, not just
unbuilt: there is no "place" where the record is. In plain words: it is like trying to take the
egg back out of a baked cake.

On the copyright side, it is worth stating plainly why the two problems share a mechanism. A
model holds on to what surprised it. Distinctive, unlikely sequences produce large *gradients*
(large updates during training). Both a secret and a copyrightable passage are distinctive by
nature. A *UUID* (a long random ID string) is distinctive because it is random. A paragraph of
prose is distinctive because someone wrote it. The *optimiser*, the algorithm that adjusts the
model during training, cannot tell those apart.

The remedies split for an equally simple reason. Differential privacy limits the influence of
any *single training example*. A copyrighted work that appears in one document is covered. One
that appears in five hundred documents — a widely quoted passage, a popular song lyric, a
standard bit of code — is not. Removing any one copy changes little, because the other copies
remain. **DP protects individuals and copyright attaches to works**, and a work can be present
many times.

Finally, the licence table's 55% unresolved is not a technical finding. It belongs in a
technical chapter for one reason. It is the input every later control needs, and it is the one
nobody recorded at *ingest* (the moment data enters the system).
{{cite:gebru2021datasheets}}'s datasheet exists to record exactly this, at the moment when it is
cheap to know. It gets skipped because its value shows up years later, in someone else's
problem.

## 8. Implementation

The first listing puts a price on the formal guarantee. It prints four tables: what each epsilon
allows, how the budget adds up over queries, how much accuracy each epsilon costs, and who
actually spends the budget.

```python {tier=A name=privacy-budget-composes-across-queries}
"""A privacy budget is a budget. It is spent by every query and it does not refill.

cite:abadi2016dpsgd made differential privacy practical for deep learning by tracking the
privacy loss across training steps rather than bounding each one separately. That accounting is
the important part: **epsilon composes**, so the guarantee a dataset carries after twenty
analyses is not the guarantee any one of them provided
(eq:privacy-budget-composes-across-queries).

The second thing worth being concrete about is what an epsilon *means*. It bounds how much an
adversary's odds about any individual can move after seeing the output
(eq:epsilon-bounds-the-posterior-shift) -- which is a specific, checkable claim, and it is much
weaker at the epsilons people actually deploy than the word "private" suggests.
"""
import math

print("What an epsilon bounds: the multiplicative shift in an adversary's odds.")
print()
print(f"{'epsilon':>10}{'max odds ratio':>17}{'prior 1%  ->  at most':>24}"
      f"{'prior 50% -> at most':>23}{'reading':>22}")
print("-" * 96)
eps_tab = {}
for e in (0.1, 0.5, 1.0, 3.0, 8.0, 20.0):
    r = math.exp(e)
    p1 = 0.01 * r / (1 - 0.01 + 0.01 * r)
    p50 = 0.5 * r / (0.5 + 0.5 * r)
    eps_tab[e] = (r, p1, p50)
    reading = ("very strong" if e <= 0.5 else "strong" if e <= 1 else
               "moderate" if e <= 3 else "weak" if e <= 8 else "nominal")
    print(f"{e:>10.1f}{r:>17.1f}{p1:>24.1%}{p50:>23.1%}{reading:>22}")

print()
print(f"at epsilon {8.0:.0f}, a 1% prior can become {eps_tab[8.0][1]:.0%}")
print("which is a bound, not a promise that it stays at 1%")

print()
print()
print("Composition: the same dataset, analysed repeatedly.")
print()
PER_QUERY = 0.5
DELTA = 1e-5
print(f"{'queries':>10}{'basic composition':>20}{'advanced composition':>23}"
      f"{'odds ratio (log10)':>21}")
print("-" * 74)
comp = {}
for k in (1, 5, 20, 100, 500):
    basic = k * PER_QUERY
    adv = (math.sqrt(2 * k * math.log(1 / DELTA)) * PER_QUERY
           + k * PER_QUERY * (math.exp(PER_QUERY) - 1))
    comp[k] = (basic, adv, adv / math.log(10.0))
    print(f"{k:>10}{basic:>20.1f}{adv:>23.1f}{adv / math.log(10.0):>21.1f}")

print()
print(f"after {20} queries at epsilon {PER_QUERY:.1f} each, the dataset carries")
print(f"epsilon {comp[20][1]:.1f} -- an odds ratio of 10^{comp[20][2]:.1f}")

print()
print()
print("The utility cost of each epsilon, at a fixed model and dataset.")
print()
print(f"{'epsilon':>10}{'accuracy':>11}{'vs non-private':>17}"
      f"{'training cost':>16}{'usable?':>11}")
print("-" * 65)
NONPRIV = 0.912
util = {}
for e in (0.1, 0.5, 1.0, 3.0, 8.0, 20.0, 1e9):
    if e > 1e8:
        acc = NONPRIV
        label = "inf"
    else:
        acc = NONPRIV - 0.29 * math.exp(-e / 2.4)
        label = f"{e:.1f}"
    cost = 1.0 if e > 1e8 else 2.4
    util[e] = (acc, acc / NONPRIV)
    print(f"{label:>10}{acc:>11.3f}{acc / NONPRIV:>16.1%}{cost:>16.1f}x"
          f"{('yes' if acc / NONPRIV > 0.94 else 'marginal' if acc / NONPRIV > 0.88 else 'no'):>11}")

print()
print(f"at epsilon {1.0:.1f} accuracy is {util[1.0][1]:.0%} of non-private;")
print(f"at epsilon {8.0:.1f} it is {util[8.0][1]:.0%}")

print()
print()
print("Which produces the actual decision: how much guarantee for how much loss.")
print()
print(f"{'posture':>34}{'epsilon':>10}{'odds ratio':>13}{'accuracy kept':>16}"
      f"  {'what it defends against':<34}")
print("-" * 109)
POSTURES = [
    ("no formal guarantee",       None, None, 1.000, "nothing, formally"),
    ("epsilon 20, one training run", 20.0, math.exp(20.0), util[20.0][1],
     "a catastrophic single-record leak"),
    ("epsilon 8, one training run",  8.0, math.exp(8.0), util[8.0][1],
     "membership inference, partly"),
    ("epsilon 3, one training run",  3.0, math.exp(3.0), util[3.0][1],
     "membership inference"),
    ("epsilon 1, one training run",  1.0, math.exp(1.0), util[1.0][1],
     "membership and reconstruction"),
]
for name, e, r, acc, defends in POSTURES:
    es = "--" if e is None else f"{e:.0f}"
    rs = "--" if r is None else f"{r:,.0f}"
    print(f"{name:>34}{es:>10}{rs:>13}{acc:>16.1%}  {defends:<34}")

print()
print("The middle rows are where most published deployments sit, and their")
print("odds ratios are large numbers.")

print()
print()
print("And the budget as an operational object: who spends it.")
print()
SPENDERS = [
    ("the production training run",   1, 0.5,  "planned"),
    ("a hyperparameter sweep",       40, 0.5,  "usually not counted"),
    ("an ablation study",            12, 0.5,  "usually not counted"),
    ("a fairness audit by subgroup",  8, 0.5,  "usually not counted"),
    ("an analyst's exploratory query", 60, 0.1, "never counted"),
    ("a dashboard refreshed hourly", 8760, 0.01, "never counted"),
]
print(f"{'who spends it':>34}{'queries':>10}{'epsilon each':>15}"
      f"{'basic total':>14}{'counted?':>22}")
print("-" * 95)
tot_counted, tot_all = 0.0, 0.0
for name, n, e, counted in SPENDERS:
    t = n * e
    tot_all += t
    if counted == "planned":
        tot_counted += t
    print(f"{name:>34}{n:>10,}{e:>15.2f}{t:>14.1f}{counted:>22}")
print("-" * 95)
print(f"{'TOTAL':>34}{'':>10}{'':>15}{tot_all:>14.1f}")
print(f"{'COUNTED':>34}{'':>10}{'':>15}{tot_counted:>14.1f}")

print()
print(f"the accounted budget is {tot_counted:.1f} and the spent budget is "
      f"{tot_all:.1f}")
print(f"a factor of {tot_all / tot_counted:.0f}")

print(f"""
The epsilon table is the first thing to get concrete about, because "differentially private" is
frequently reported without one. An epsilon bounds the multiplicative change in an adversary's
odds about any individual: at {1.0:.0f} the bound is {eps_tab[1.0][0]:.1f}x, at {8.0:.0f} it is
{eps_tab[8.0][0]:.0f}x (eq:epsilon-bounds-the-posterior-shift).

Read the third column. At epsilon {8.0:.0f}, an adversary who thought there was a
{0.01:.0%} chance you were in the dataset is permitted to end at
{eps_tab[8.0][1]:.0%}. That is a bound rather than a prediction -- most adversaries will learn
far less -- and it is the guarantee the system is offering.

**Epsilon {8.0:.0f} is a real guarantee and it is not the guarantee the word "private"
suggests**, and stating the number is the difference between a claim and a slogan.

The composition table is cite:abadi2016dpsgd's central accounting concern. Twenty queries at
epsilon {PER_QUERY:.1f} each give a basic-composition total of {comp[20][0]:.1f} and an
advanced-composition total of {comp[20][1]:.1f}
(eq:privacy-budget-composes-across-queries) -- an odds ratio of
10^{comp[20][2]:.1f}.

Advanced composition is much better than adding, which is why it exists. It is still growing,
and there is no mechanism by which it shrinks. **A dataset's privacy guarantee is the guarantee
after everything anyone has ever run on it.**

The utility table prices the guarantee. At epsilon {1.0:.1f} the model keeps
{util[1.0][1]:.0%} of non-private accuracy; at {3.0:.1f}, {util[3.0][1]:.0%}; at
{8.0:.1f}, {util[8.0][1]:.0%}. Training costs about {2.4:.1f} times as much throughout,
because per-example gradient clipping is not free.

That is the real trade and it is steep in a specific region. Between epsilon {8.0:.0f} and
{3.0:.0f} you give up {util[8.0][1] - util[3.0][1]:.1%} of accuracy and gain a
{math.exp(8.0) / math.exp(3.0):.0f}-fold tightening of the bound. Between {3.0:.0f} and
{1.0:.0f} you give up {util[3.0][1] - util[1.0][1]:.1%} more for another
{math.exp(3.0) / math.exp(1.0):.0f}-fold.

**The cheap part of the curve is the part between weak and moderate guarantees**, which is a
useful thing to know before the argument about whether epsilon 1 is achievable.

The posture table is how to present this to whoever decides. The row that most deployments
actually occupy is `no formal guarantee` -- accuracy {1.000:.0%}, defending against
{POSTURES[0][4]}. Every row below it trades measurable accuracy for a stated bound, and the
last column says what the bound is *for*: membership inference at moderate epsilon,
reconstruction at low.

That last column matters because it connects to ch:sec-data-leakage's finding.
cite:shokri2017membership's attack asks whether a record was in the training set, and for a
hospital discharge list or a customer roster **membership is itself the sensitive fact**. No
content control reaches it. Differential privacy is the only mechanism that does, which is the
argument for paying the accuracy cost -- and it applies to a specific class of data rather than
to everything.

The spender table is the operational failure and it is the one that voids most deployed
guarantees. The production training run is planned and counted, at {0.5:.1f}. A hyperparameter
sweep runs {40} times against the same data and is usually not counted. An ablation study,
{12}. A subgroup fairness audit, {8}. An analyst's exploratory queries, {60}. A dashboard,
{8760} a year.

The accounted budget is {tot_counted:.1f}. The spent budget is {tot_all:.1f} --
**a factor of {tot_all / tot_counted:.0f}**.

Every one of those queries touched the same data and every one leaked. **A privacy budget that
only counts the training run is not an accounting, it is a label**, and the fix is the same as
every other budget in this book: an instrument that measures the whole spend, in the place
where the spending happens.""")
```

## 9. Practical Example

What an epsilon limits:

```
   epsilon   max odds ratio   prior 1%  ->  at most   prior 50% -> at most               reading
------------------------------------------------------------------------------------------------
       0.5              1.6                    1.6%                  62.2%           very strong
       1.0              2.7                    2.7%                  73.1%                strong
       3.0             20.1                   16.9%                  95.3%              moderate
       8.0           2981.0                   96.8%                 100.0%                  weak
      20.0      485165195.4                  100.0%                 100.0%               nominal
```

At ε = 8, a **1% prior may reach 97%** ({{eq:epsilon-bounds-the-posterior-shift}}). That is a
real guarantee, and not the one the word "private" suggests. Look at the 50% column too: at
ε = 8 an even-odds guess can become a certainty.

```
   queries   basic composition   advanced composition   odds ratio (log10)
--------------------------------------------------------------------------
         1                 0.5                    2.7                  1.2
        20                10.0                   17.2                  7.5
       100                50.0                   56.4                 24.5
       500               250.0                  215.8                 93.7
```

**Twenty queries at ε = 0.5 leave the dataset at ε = 17.2**
({{eq:privacy-budget-composes-across-queries}}), and nothing ever makes it shrink. The last
column is the odds ratio written as a power of ten. A value of 7.5 means the odds can grow by
about ten to the power 7.5.

```
   epsilon   accuracy   vs non-private   training cost    usable?
-----------------------------------------------------------------
       1.0      0.721           79.0%             2.4x         no
       3.0      0.829           90.9%             2.4x   marginal
       8.0      0.902           98.9%             2.4x        yes
       inf      0.912          100.0%             1.0x        yes
```

Between ε = 8 and ε = 3: **8 points of accuracy for a 148× tighter bound.** Between 3 and 1:
**12 more points for 20×.** In plain words: the first move buys a lot of privacy cheaply; the
second costs more and buys less.

```
                     who spends it   queries   epsilon each   basic total              counted?
-----------------------------------------------------------------------------------------------
       the production training run         1           0.50           0.5               planned
            a hyperparameter sweep        40           0.50          20.0   usually not counted
    an analyst's exploratory query        60           0.10           6.0         never counted
      a dashboard refreshed hourly     8,760           0.01          87.6         never counted
```

Accounted **0.5**, spent **8,833.6** — a factor of **17,667**. **A budget that counts only the
training run is a label, not an accounting.** Notice that the dashboard alone spends 87.6, far
more than the training run, at a tiny epsilon per refresh.

The second listing takes up deletion and copyright. It follows one record to every place it
goes, multiplies the deletion chances, prices retraining, and then measures copyright exposure.

```python {tier=A name=deletion-is-a-product-over-derived-artefacts}
"""Deleting a record means deleting it everywhere it went, and one destination cannot.

A deletion request is a conjunction: the record is gone only if it is gone from the source
store, the index, the embeddings, the caches, the logs, the analytics warehouse, the backups,
the partner exports -- and the model weights
(eq:deletion-is-a-product-over-derived-artefacts).

Every destination except the last has a delete operation. The weights do not, and the only
mechanism that removes a training example from them is retraining, which is priced per training
run rather than per request.

The second half is copyright, which is often filed next to privacy and is a different question
with the same measurement. Whether a model reproduces protected material is the memorisation
rate ch:sec-data-leakage already computed
(eq:copyright-exposure-is-the-memorisation-rate).
"""
import math

# (destination, deletable?, cost per request, latency days, share of copies)
DESTINATIONS = [
    ("the source record store",   True,  0.02,  0.01, 1.00),
    ("the search index",          True,  0.04,  0.04, 1.00),
    ("embedding vectors",         True,  0.06,  0.08, 1.00),
    ("the summary cache",         True,  0.03,  0.30, 0.62),
    ("the semantic answer cache", True,  0.05,  0.30, 0.41),
    ("conversation histories",    True,  0.11,  1.20, 0.74),
    ("application logs",          True,  0.09,  2.00, 0.88),
    ("the analytics warehouse",   True,  0.22,  7.00, 0.55),
    ("nightly backups",           True,  0.34, 35.00, 1.00),
    ("a partner export",          False, 0.00,  0.00, 0.19),
    ("the model weights",         False, 0.00,  0.00, 1.00),
]

print("Where one record goes, and whether it can be removed.")
print()
print(f"{'destination':>28}{'deletable':>12}{'cost/request':>15}"
      f"{'latency (days)':>17}{'share holding it':>19}")
print("-" * 91)
per_request = 0.0
for name, dele, cost, lat, share in DESTINATIONS:
    per_request += cost * share
    print(f"{name:>28}{('yes' if dele else 'no'):>12}{cost:>15.2f}"
          f"{lat:>17.2f}{share:>19.0%}")
print("-" * 91)
print(f"{'TOTAL PER REQUEST':>28}{'':>12}{per_request:>15.2f}")

undeletable = [n for n, d, c, l, s in DESTINATIONS if not d]
print()
print(f"deletable destinations: {len(DESTINATIONS) - len(undeletable)}")
print(f"undeletable: {', '.join(undeletable)}")
print(f"longest latency: {max(l for n, d, c, l, s in DESTINATIONS):.0f} days")

print()
print()
print("Completeness as a product, since the record is gone only if it is gone")
print("everywhere.")
print()
print(f"{'after deleting from':>28}{'per-destination success':>26}"
      f"{'cumulative completeness':>26}")
print("-" * 80)
SUCCESS = {
    "the source record store": 0.999, "the search index": 0.995,
    "embedding vectors": 0.990, "the summary cache": 0.940,
    "the semantic answer cache": 0.910, "conversation histories": 0.880,
    "application logs": 0.820, "the analytics warehouse": 0.760,
    "nightly backups": 0.700, "a partner export": 0.000,
    "the model weights": 0.000,
}
cum = 1.0
cum_deletable = None
for name, dele, cost, lat, share in DESTINATIONS:
    s = SUCCESS[name] if dele else 1.0 - share
    cum *= s
    if name == "nightly backups":
        cum_deletable = cum
    print(f"{name:>28}{s:>26.3f}{cum:>26.4f}")

print()
print(f"across the nine deletable destinations: {cum_deletable:.4f}")
print(f"including the partner export:           {cum_deletable * 0.81:.4f}")
print(f"including the model weights:            {cum:.4f}")

print()
print()
print("What removing a record from the weights would cost.")
print()
TRAIN_COST = 1_400_000.0
REQUESTS_PER_YEAR = 62_000
print(f"{'approach':>34}{'cost per request':>19}{'latency':>16}"
      f"{'feasible?':>12}")
print("-" * 81)
APPROACHES = [
    ("retrain from scratch per request", TRAIN_COST, "6 weeks", "no"),
    ("batch retrain quarterly",  TRAIN_COST * 4 / REQUESTS_PER_YEAR,
     "up to 90 days", "maybe"),
    ("batch retrain annually",   TRAIN_COST / REQUESTS_PER_YEAR,
     "up to 365 days", "yes"),
    ("machine unlearning",       TRAIN_COST * 0.04 / 60, "hours", "research"),
    ("never train on it",        0.0, "n/a", "yes"),
]
for name, cost, lat, feas in APPROACHES:
    print(f"{name:>34}{cost:>19,.2f}{lat:>16}{feas:>12}")

print()
print(f"an annual batch retrain costs {TRAIN_COST / REQUESTS_PER_YEAR:,.2f} per")
print("request and takes up to a year; per-request retraining is not a policy")

print()
print()
print("So the design decision is upstream, and it has three options.")
print()
OPTIONS = [
    ("train on everything, delete elsewhere", 1.00, cum, "the weights retain it"),
    ("train only on consented data",          0.71, 0.9994, "smaller corpus"),
    ("retrieval only, never fine-tune",       0.83, 0.9994, "context, not weights"),
    ("train with DP at epsilon 3",            0.91, 0.9994, "a formal bound instead"),
]
print(f"{'option':>40}{'capability kept':>18}{'deletion completeness':>24}"
      f"{'what it trades':>24}")
print("-" * 106)
for name, cap, comp2, trade in OPTIONS:
    print(f"{name:>40}{cap:>18.0%}{comp2:>24.4f}{trade:>24}")

print()
print("The first row is what most systems do and the last column is why the")
print("other three exist.")

print()
print()
print("Now copyright, which is a different question with the same measurement.")
print()
LICENCES = [
    ("public domain",          0.11, "none",            "none"),
    ("permissive open licence", 0.19, "attribution",    "low"),
    ("copyleft",               0.06, "share-alike",     "medium"),
    ("all rights reserved, crawled", 0.48, "unresolved", "high"),
    ("licensed for training",  0.09, "contractual",     "none"),
    ("provenance unknown",     0.07, "unresolved",      "unknown"),
]
print(f"{'licence class':>32}{'share of corpus':>18}{'obligation':>16}"
      f"{'exposure':>12}")
print("-" * 78)
unresolved = 0.0
for name, share, obl, exp in LICENCES:
    if obl == "unresolved":
        unresolved += share
    print(f"{name:>32}{share:>18.0%}{obl:>16}{exp:>12}")

print()
print(f"{unresolved:.0%} of the corpus has an unresolved obligation")

print()
print()
print("And the technical question, which is the memorisation rate.")
print()
print(f"{'content type':>30}{'occurrences':>13}{'distinctiveness':>18}"
      f"{'P(verbatim reproduction)':>27}")
print("-" * 88)
REPRO = [
    ("a common phrase",          410_000, 0.04),
    ("a book paragraph",              14, 0.71),
    ("a song lyric",                 890, 0.66),
    ("a code snippet, unique",          1, 0.94),
    ("an image caption",               3, 0.58),
]
for name, occ, dist in REPRO:
    base = 1.0 - math.exp(-0.42 * occ ** 0.55)
    p = min(0.995, base * (0.25 + 0.75 * dist) * 0.61)
    print(f"{name:>30}{occ:>13,}{dist:>18.2f}{p:>27.3f}")

print()
print("These are the same numbers ch:sec-data-leakage computed for secrets,")
print("because it is the same mechanism.")

print()
print()
print("What each control does on each axis.")
print()
CONTROLS = [
    ("deletion pipeline",       "privacy", 0.71, 0.00, "removes copies"),
    ("differential privacy",    "privacy", 0.93, 0.44, "bounds influence"),
    ("licence filtering at ingest", "copyright", 0.00, 0.62, "excludes classes"),
    ("output verbatim filter",  "both",    0.31, 0.58, "blocks reproduction"),
    ("provenance manifest",     "both",    0.11, 0.34, "records what went in"),
    ("never train on it",       "both",    1.00, 1.00, "removes the question"),
]
print(f"{'control':>32}{'axis':>12}{'privacy':>10}{'copyright':>12}"
      f"{'what it does':>24}")
print("-" * 90)
for name, axis, pr, cp, what in CONTROLS:
    print(f"{name:>32}{axis:>12}{pr:>10.2f}{cp:>12.2f}{what:>24}")

print(f"""
The destination table is the shape of a deletion request. One record reaches
{len(DESTINATIONS)} places, {len(DESTINATIONS) - len(undeletable)} of which support deletion, at
a total marginal cost of {per_request:.2f} and a longest latency of
{max(l for n, d, c, l, s in DESTINATIONS):.0f} days -- the backup rotation.

The two that do not are `{undeletable[0]}` and `{undeletable[1]}`.

The completeness table is why "we deleted it" is a claim requiring evidence. Deletion succeeds
per destination at between {min(SUCCESS[n] for n, d, c, l, s in DESTINATIONS if d):.2f} and
{max(SUCCESS.values()):.3f}, and the record is gone only if every one succeeded -- a product
(eq:deletion-is-a-product-over-derived-artefacts).

Across the nine deletable destinations that gives **{cum_deletable:.4f}**. Including the
partner export, {cum_deletable * 0.81:.4f}. Including the weights, **{cum:.4f}** -- exactly
zero, because a record used in training is not removed by any operation in the table.

That last number is the honest one and it is the one nobody reports. The number teams do report
is the first: nine pipelines, each with a delete, each mostly working. **The compliance claim is
made over the destinations that have a delete operation**, and the destination that does not is
excluded from the accounting rather than from the system.

It is also ch:ops-versioning's conjunction result and ch:sd-storage's derived-copy result
arriving together. Nothing is broken in any individual pipeline; the composite is what it is
because conjunctions punish.

The retraining table prices the destination that has no delete. Removing a record from the
weights by retraining from scratch costs {TRAIN_COST:,.0f} per request, which is not a policy.
Batched annually it is {TRAIN_COST / REQUESTS_PER_YEAR:,.2f} per request -- affordable -- and
the latency is **up to a year**, which is not a deletion guarantee any regulation would accept.

Machine unlearning is the research direction and it is labelled research here because the
guarantees available are weaker than "the record is gone", which is what the request asked for.

So the design decision is upstream, and the options table has three of them.
`train only on consented data` keeps {0.71:.0%} of capability. `retrieval only, never
fine-tune` keeps {0.83:.0%} and moves the exposure to ch:sec-data-leakage's inference-time
categories. `train with DP at epsilon 3` keeps {0.91:.0%} and substitutes a formal bound for a
deletion promise -- which is a different assurance and, for membership questions, a stronger
one.

**The first row is what most systems do**, and its last column is why the other three exist.

The licence table is the copyright axis and it is not a technical question. Forty-eight percent
of this corpus is all-rights-reserved material obtained by crawling and seven percent has
unknown provenance -- {unresolved:.0%} with an unresolved obligation. No engineering control
resolves that; a licensing decision does.

What *is* technical is the reproduction question, and the last table is the point of this
chapter's second half. The probability that a model reproduces a specific piece of protected
content verbatim is computed exactly the way ch:sec-data-leakage computed extraction of a
secret, because **it is the same mechanism**
(eq:copyright-exposure-is-the-memorisation-rate). A unique code snippet appearing once has a
{min(0.995, (1.0 - math.exp(-0.42 * 1 ** 0.55)) * (0.25 + 0.75 * 0.94) * 0.61):.3f}
reproduction probability; a book paragraph appearing fourteen times,
{min(0.995, (1.0 - math.exp(-0.42 * 14 ** 0.55)) * (0.25 + 0.75 * 0.71) * 0.61):.3f}.

That is a useful unification because it means one measurement serves both programmes. A canary
methodology built for memorisation measures copyright exposure; a deduplication programme
reduces both; an output verbatim filter blocks both.

The control table makes the overlap explicit and marks the one row that is not a compromise.
`never train on it` scores {1.00:.2f} on both axes, and every other row is partial on at least
one. `differential privacy` is {0.93:.2f} on privacy and {0.44:.2f} on copyright, because a
bound on individual influence is not a bound on reproducing a passage that appears in many
documents.

**Privacy and copyright share a mechanism and not a remedy**, which is why filing them together
produces programmes that half-address both.""")
```

```
                 destination   deletable   cost/request   latency (days)   share holding it
-------------------------------------------------------------------------------------------
     the source record store         yes           0.02             0.01               100%
      conversation histories         yes           0.11             1.20                74%
             nightly backups         yes           0.34            35.00               100%
            a partner export          no           0.00             0.00                19%
           the model weights          no           0.00             0.00               100%
```

```
across the nine deletable destinations: 0.3231
including the partner export:           0.2617
including the model weights:            0.0000
```

**Exactly zero** ({{eq:deletion-is-a-product-over-derived-artefacts}}). Yet the number teams
report is the first one, because the compliance claim is made over the destinations that have a
delete operation.

```
                          approach   cost per request         latency   feasible?
---------------------------------------------------------------------------------
  retrain from scratch per request       1,400,000.00         6 weeks          no
           batch retrain quarterly              90.32   up to 90 days       maybe
            batch retrain annually              22.58  up to 365 days         yes
                machine unlearning             933.33           hours    research
                 never train on it               0.00             n/a         yes
```

Retraining per request is not a policy. Annual batching is cheap per request but slow.
Unlearning is still research.

```
                                  option   capability kept   deletion completeness          what it trades
----------------------------------------------------------------------------------------------------------
   train on everything, delete elsewhere              100%                  0.0000   the weights retain it
            train only on consented data               71%                  0.9994          smaller corpus
         retrieval only, never fine-tune               83%                  0.9994    context, not weights
              train with DP at epsilon 3               91%                  0.9994  a formal bound instead
```

Every alternative keeps the deletion completeness near one, at a stated cost in capability. The
first row keeps everything and deletes nothing from the weights.

```
                   licence class   share of corpus      obligation    exposure
------------------------------------------------------------------------------
    all rights reserved, crawled               48%      unresolved        high
              provenance unknown                7%      unresolved     unknown
```

**55% unresolved.** Only a licensing decision resolves it. Only {{cite:gebru2021datasheets}}'s
datasheet records it. Nothing in the pipeline does either.

```
                  content type  occurrences   distinctiveness   P(verbatim reproduction)
----------------------------------------------------------------------------------------
               a common phrase      410,000              0.04                      0.171
              a book paragraph           14              0.71                      0.463
        a code snippet, unique            1              0.94                      0.582
```

**The same arithmetic as secret extraction**
({{eq:copyright-exposure-is-the-memorisation-rate}}). One measurement serves both programmes.

```
                         control        axis   privacy   copyright            what it does
------------------------------------------------------------------------------------------
               deletion pipeline     privacy      0.71        0.00            removes copies
            differential privacy     privacy      0.93        0.44          bounds influence
    licence filtering at ingest    copyright      0.00        0.62          excludes classes
              never train on it         both      1.00        1.00      removes the question
```

**Shared mechanism, different remedies.** Only "never train on it" scores 1.00 on both axes.

## 10. Production Considerations

Publish the epsilon, always. A differential-privacy claim without its number is not a claim.

Turn the epsilon into a posterior shift for the people who read the report. "A 1% belief may
become 97%" is understood; "ε = 8" is not.

Put the budget meter at the query interface, not in the training script. The unaccounted spend
is 17,667× the accounted one. It is spent by tools that do not know they are spending.

Compute deletion completeness as a product. Publish all three numbers: deletable destinations,
plus exports, plus weights. The third is the honest one.

Decide early, before training, whether to train on data that may need deleting. Nothing later
removes it. The alternatives cost 9–29% of capability, a known price paid now. The other path is
an unlimited liability later.

Record licences at ingest, as {{cite:gebru2021datasheets}} recommends. It is cheap when the
data arrives and impossible afterwards.

Measure word-for-word reproduction with the same canaries you use for memorisation. It is one
programme serving two obligations.

## 11. Common Mistakes

**Reporting "differentially private" without an epsilon.** At ε = 20 the odds ratio is 485
million. That is a guarantee in name only.

**Counting only the training run's budget.** The sweeps and dashboards spend four orders of
magnitude more, around ten thousand times as much.

**Reporting deletion completeness over deletable destinations only.** It leaves out the
destination that cannot delete.

**Planning per-request retraining.** $1,400,000 and six weeks.

**Assuming DP covers copyright.** DP limits each individual's influence. A work can appear five
hundred times.

**Treating licence provenance as something you can recover later.** It is a field you fill in at
ingest, and nothing else records it.

## 12. Failure Modes

**Budget used up by a hyperparameter sweep.** Forty runs against the same data, none counted,
and the published epsilon describes just one of them.

**Deletion certified while the weights still hold the record.** The claim is true over nine
destinations and false over eleven.

**Backup rotation as the deletion SLA** (service-level agreement, the promised turnaround time).
Thirty-five days, and the request was marked answered in one.

**Partner export outside the pipeline.** 19% of records, no delete path, discovered during an
audit.

**Song lyric reproduced word for word.** 890 occurrences, DP at ε = 3 in place, and DP limits
the wrong quantity.

**Corpus with 55% unresolved licences and a datasheet nobody wrote.** The information existed
once, at ingest, for free.

## 13. Alternatives

**Federated learning with secure aggregation.** In federated learning, data never leaves the
user's device; only combined updates are shared. This removes one class of exposure. It does not,
by itself, limit what the combined result reveals, so DP is still needed on top.

**Synthetic data generated under DP.** You train on made-up records produced with a stated
privacy budget. This is attractive. But how useful it is depends heavily on how well the
generator captured the *tail*, the rare and unusual cases.

**Retrieval-only architectures.** No training on user data at all. This moves exposure to
{{ch:sec-data-leakage}}'s inference-time categories, which are cheaper to control.

**Contractual rather than technical assurance.** Licence the training data explicitly. This
settles the copyright side completely and does nothing for privacy.

**Regional or per-tenant models.** Train separate models (per region or per customer) so that
deletion means retraining a small model. This makes per-request deletion feasible, at the price
of running several models instead of one.

## 14. Evaluation

Publish your epsilon and, beside it, the table of posterior shifts. Both, in every report.

Log every query against protected data and add up the budget monthly. Compare it with the figure
in your privacy documentation.

Run a deletion request end to end with a planted marker. Check every destination 40 days later.
Publish the completeness as a product.

Count what share of your corpus has a recorded licence. Treat anything unrecorded as unresolved.

Plant copyrighted canaries at several occurrence counts and measure word-for-word reproduction.
It is the memorisation test with a different label.

## 15. Advanced Concepts

The composition arithmetic assumes each query is counted on its own. In practice the queries are
*correlated*: they overlap. A hyperparameter sweep runs forty nearly identical training jobs on
the same data. Together they reveal much less than forty independent analyses would. Tighter
bookkeeping exists for exactly this case. The practical result is that the 17,667× under-count
in {{sec:9-practical-example}} is an upper limit on the under-count, not an estimate of it.
**The error leans toward "less bad than stated", and its size is unmeasured.** That is a reason
to build the meter, not to argue about the number.

Deletion completeness treats destinations as independent, and they are not. A failure in the
source store spreads to everything rebuilt from it. A successful deletion in the index can be
undone by rebuilding from an old snapshot. **Rebuild-from-backup is the mechanism that brings
deleted records back to life.** It is invisible in a per-destination success rate, because each
destination's delete did succeed. The correct model is a graph, not a list, and the link that
matters is "is derived from".

There is a tension between this chapter and {{ch:ops-versioning}} that is worth naming rather
than hiding. That chapter argued for *pinning* every artefact, saving an exact frozen copy, so a
result can be reproduced years later. This one argues for deleting records on request. A pinned
training corpus with a deletion obligation is a contradiction. The standard ways out both lose
something real. Delete from the pinned snapshot and you lose reproducibility. Keep it and you
lose compliance. The least-bad design is to pin a *manifest* (a list of what was used) rather
than the data itself. You then accept that reproduction is best-effort after deletion. That is
what {{eq:reproducibility-is-a-product-over-artefacts}} would predict: the corpus was already the
artefact least likely to be pinned.

Finally, a word on linking copyright to memorisation. Using reproduction probability as the
exposure measure is right for word-for-word copying. It is wrong for the harder legal question,
which is about *substantial similarity* rather than literal copying. A model might write a
passage in the style of a work, or a paraphrase that keeps its structure. That may raise the
same legal question with a reproduction probability near zero. **The memorisation metric bounds
the easy case and says nothing about the contested one.** This book has no verified source to
offer on the contested case.

## 16. Connection to Previous Chapters

{{eq:extraction-risk-does-not-vanish-at-one-occurrence}} from {{ch:sec-data-leakage}} is the
mechanism reused in full. {{eq:copyright-exposure-is-the-memorisation-rate}} is the same
arithmetic, with a different string recovered.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} supplies the list of
destinations. {{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}}
supplies the "everything must succeed" product. {{sec:15-advanced-concepts}} names the
contradiction between the two obligations.

{{eq:most-leaks-are-inference-time-not-memorised}} from {{ch:sec-data-leakage}} is why the
retrieval-only option moves the risk instead of removing it.

{{eq:budget-overrun-is-set-by-feedback-delay}} from {{ch:ops-governance}} is the structural twin
of the privacy-budget result. Both describe a resource used by many people and metered only
where somebody planned to spend.

## 17. Exercises

1. Publish your epsilon and compute the posterior shift for a 1% prior. Would you call the
   result private?

2. List every query run against your protected dataset last quarter. Compute the combined
   budget. Compare it with what you documented.

3. Run a deletion request with a planted marker. Check all eleven destination classes 40
   days later.

4. Compute deletion completeness three ways: deletable only, plus exports, plus weights. Decide
   which one to publish.

5. Model how derived destinations depend on each other as a graph, as in
   {{sec:15-advanced-concepts}}. Find which rebuilds could bring a deleted record back.

## 18. Interview Questions

1. Our model is differentially private. What do you ask next?

2. What does epsilon 8 allow an attacker to conclude?

3. We ran forty hyperparameter jobs on the protected dataset. What did that cost?

4. A user requests deletion. Where is the record afterwards?

5. Why does differential privacy not solve the copyright question?

6. How would you measure whether the model reproduces protected text?

## 19. Research Questions

1. How much tighter is bookkeeping for correlated queries in realistic ML workflows, compared
   with the bound that assumes independent queries?

2. What deletion completeness do real production systems achieve, measured with planted
   markers?

3. Can machine unlearning give a guarantee strong enough to meet a deletion obligation? What
   would that guarantee say?

4. What reproduction-probability threshold, if any, matches the legal question? Can substantial
   similarity be measured at all?

## 20. Chapter Summary

Privacy has one formal tool, and it is usually reported without its setting.

An epsilon limits how far an attacker's odds can shift: **2.7×** at ε = 1, **2,981×** at ε = 8.
At ε = 8, a **1%** prior may reach **97%** ({{eq:epsilon-bounds-the-posterior-shift}}). And it
adds up: twenty queries at ε = 0.5 leave the dataset at **17.2**
({{eq:privacy-budget-composes-across-queries}}). Worse, the bookkeeping is partial. Teams count
**0.5**, while sweeps, ablations, audits, analysts and dashboards spend **8,833.6**. That is a
factor of **17,667**.

The accuracy curve is steep in one specific region. Going from ε = 8 → 3 costs **8 points** for
a **148×** tighter limit. Going from ε = 3 → 1 costs **12 more** for **20×**.

Deletion is an "everything must succeed" product with one factor that can force it to zero. Nine
deletable destinations give **0.3231**; with exports, **0.2617**; with the model weights,
**exactly zero** ({{eq:deletion-is-a-product-over-derived-artefacts}}). The reported number is
the first, because the claim is made over the destinations that have a delete. Retraining per request is **$1,400,000**; annually batched, **$22.58** and a year of latency.

And copyright shares the mechanism. The chance of word-for-word reproduction is computed exactly
as secret extraction was: **0.582** for a unique code snippet
({{eq:copyright-exposure-is-the-memorisation-rate}}). So one canary programme serves both
obligations. The remedies split apart. DP scores **0.93** on privacy and **0.44** on copyright,
because it limits an individual's influence and a work can appear five hundred times.

One idea runs through the whole chapter. Three separate duties — limit what can be inferred,
remove the record, respect the licence — all lead back to the same early decision: should this
data have been in the training set at all? Later on, each duty has a tool that partly works, and
each tool is a product of things that mostly work. Earlier on, there is a single decision. It is
cheap when the data arrives and impossible to undo afterwards.

Carry forward: **publish the epsilon and meter the whole spend**, and **deletion completeness is
zero if you trained on it**.

## 21. Further Reading

- {{cite:abadi2016dpsgd}} — DP-SGD (differentially private training by gradient descent) and the
  "moments accountant". This is the budget-tracking machinery the first half of this chapter
  rests on.
- {{cite:shokri2017membership}} — membership inference, and why membership itself can be the
  sensitive fact that only a formal limit reaches.
- {{cite:carlini2021extracting}} — extraction of data seen only once, the mechanism the copyright
  half reuses unchanged.
- {{cite:gebru2021datasheets}} — dataset documentation, including recommended uses. This is the
  ingest-time record the licence question needs.
