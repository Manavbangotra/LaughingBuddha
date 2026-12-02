---
id: llm-hallucination
number: 96
part: X
tier: full
status: draft
requires: [llm-next-token, llm-decoding, llm-function-calling, fm-pretraining,
           fm-rlhf, nlp-extraction, ml-metrics]
provides: [hallucination-taxonomy, intrinsic-hallucination, extrinsic-hallucination,
           groundedness, faithfulness-metric, abstention, citation-checking,
           objective-truthfulness-gap, confabulation]
citations: [ji2023survey, kadavath2022, ouyang2022, holtzman2020, liu2023lost,
            brown2020, lee2022dedup, guo2017calibration]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why *hallucination* — a model stating false things with confidence —
   follows from the training goal, not from a defect.
2. Tell apart *intrinsic* hallucination (contradicting a source you gave it) from
   *extrinsic* hallucination (claiming things the source does not cover). Say
   why this difference decides how you fix it.
3. Explain, using {{eq:rlhf-optimal-policy}}, why alignment makes confident
   fabrication more common.
4. Build a *groundedness check* — a test of whether each claim is supported by a
   source. State exactly what it catches and what it misses.
5. Build an *abstention policy* — a rule for when the system should decline to
   answer. Compute how much *coverage* (the share of questions answered) it
   costs.
6. Rank fixes by which kind of failure each one deals with.
7. Judge a claim about hallucination, including what the measurement cannot see.

## 2. Why This Matters

**This is the failure mode that decides whether an LLM system can be used for
real at all.** It is also the one most often attacked with the wrong tool. Teams
measure one kind of hallucination while fixing another. That is why so many
efforts to reduce it disappoint.

**It is not a bug someone introduced.** {{eq:clm-loss}}, the training loss, has
no term for truth. The training goal rewards a *plausible* next piece of text.
Imagine a model that said "I don't know" where its training text said something
confident. That model would score *worse*. So hallucination is the training goal
working exactly as written. Treating it as a defect to be patched misunderstands
where it comes from. In plain words: you trained a very good mimic, and it
mimics confident writing even when it has nothing to say.

**Alignment makes it worse, in a predictable direction.** *Alignment* is the
extra training that makes a model helpful and polite, often using human ratings.
{{ch:llm-next-token}} showed that {{eq:rlhf-optimal-policy}} damages
*calibration* (how well the model's confidence matches how often it is right).
That happens because human raters prefer confident answers. The same mechanism
produces confident fabrication. In the rating data, a careful, hedged correct
answer loses to a decisive wrong one, and the *reward model* (the model trained
to predict rater preferences) learns that lesson.

**And the most useful distinction is old and too little used.**
{{cite:ji2023survey}}'s split between intrinsic and extrinsic hallucination is a
practical tool, not just a way of sorting. The two kinds have different detection
methods, different fixes and different costs. Mixing them up is the single most
common error in this area.

## 3. Prerequisites

You will need these earlier chapters.
{{ch:llm-next-token}} covers calibration and {{eq:two-uncertainties}}. The key
point there: the softmax cannot express *epistemic* uncertainty (uncertainty
because the model simply does not know), and that is most of the problem.
{{ch:fm-pretraining}} covers the training objective. {{ch:fm-rlhf}} covers
{{eq:rlhf-optimal-policy}} and the biases toward long and confident answers.
{{ch:llm-decoding}} covers the role of temperature. {{ch:nlp-extraction}}
covers span grounding (checking that a claim matches an exact piece of the
source), which comes back here as the strongest cheap defence.
{{ch:ml-metrics}} covers precision and recall, which abstention trades against
each other.

## 4. Intuitive Explanation

The model tells you, confidently and in smooth prose, that a paper you have never
heard of was published in *Nature* in 2019 by three authors whose names sound
right. None of it is true.

**Nothing went wrong.** The model was trained to continue text plausibly, and
that is a plausible continuation. Nowhere in {{eq:clm-loss}} is there a term that
separates "true" from "typical". The loss is measured against what the training
text (the *corpus*) said, and the corpus is full of confident claims.

> NOTE: "Hallucination" is a poor name. "Confabulation" is closer. The model is
> not seeing something that is not there. It is *producing a plausible
> completion when it has no grounds for one* — which is exactly what it was
> trained to do. The name matters. "Hallucination" suggests a malfunction that
> can be fixed. "Confabulation" suggests a built-in property that can only be
> reduced. The second way of thinking leads to better engineering.

**There are two kinds, and the difference decides everything.**

**Intrinsic** hallucination contradicts a source you supplied. The document says
the meeting is on Tuesday; the summary says Thursday. **You can check this**
against the source, cheaply and mechanically.

**Extrinsic** hallucination claims something the source does not talk about. The
document says nothing about who attended; the summary says forty people came.
**You cannot check this against the source.** You need outside knowledge, or you
must decide that anything unsupported is not allowed.

**Why the difference matters in practice:** retrieval (fetching relevant
documents for the model) fixes extrinsic hallucination, because it supplies the
missing grounds. It does nothing for intrinsic hallucination, where the grounds
were already there and the model contradicted them. Citation checking fixes
intrinsic hallucination. It does nothing for extrinsic claims that cite nothing.
**A team that adds retrieval to fix a contradiction problem has bought the wrong
fix.** This happens all the time. It is like buying a bigger dictionary for a
student who misreads the one they already have.

**And a third thing that is not hallucination at all.** A model that is simply
*wrong* — it worked something out incorrectly, or misread a number — is making
an error, not confabulating. The difference matters because errors get better
with better models, while confabulation gets better with better grounding.

**The mental model:** the model produces the most plausible continuation of its
context. When the context does not settle the answer, it produces a plausible
one anyway. Here is where this picture breaks down. "Plausible" means plausible
according to the training data. So hallucination gathers exactly where the
corpus was confident and the world is uncertain: little-known people and things,
recent events, and specific numbers.

## 5. Formal Explanation

### 5.1 Why the objective permits it

Training minimises {{eq:clm-loss}}. The best possible result is the true
conditional distribution of the *corpus* — that is, exactly how likely each next
word was in the training text:

$$
q^*(\cdot\given c) = p_{\text{corpus}}(\cdot\given c)
$$ (eq:corpus-optimum)

For a factual question, $p_{\text{corpus}}$ puts its probability on whatever the
corpus said. If the corpus contained confident statements — and text
overwhelmingly does — the model reproduces that confidence. **No term anywhere
rewards correctly admitting ignorance.** And because of
{{eq:cross-entropy-decomposition}}'s *properness* (the loss is lowest only when
you match the true distribution exactly), hedging where the corpus did not hedge
*raises* the loss. In plain words: the model is penalised for sounding less sure
than its textbooks.

$\square$

### 5.2 The taxonomy

Take a generated statement $s$ and a provided source $D$:

$$
\begin{aligned}
&\text{intrinsic:} && s \text{ contradicts } D\\
&\text{extrinsic:} && s \text{ is unsupported by } D \text{ and does not contradict it}\\
&\text{grounded:} && s \text{ is entailed by } D
\end{aligned}
$$ (eq:hallucination-taxonomy)

{#tbl:hallucination-types caption="The two hallucination types and their mitigations. The rows require different machinery, and applying one row's fix to the other row's problem is the most common error in this area."}

| | Intrinsic | Extrinsic |
|---|---|---|
| Relation to source | contradicts | unsupported |
| Detectable from source alone | **yes** | **no** |
| Fixed by retrieval | no | yes |
| Fixed by citation checking | yes | partly |
| Fixed by abstention | partly | yes |
| Typical cause | attention/position failure | no grounds available |

### 5.3 Groundedness

Split a claim $s$ into *atomic assertions* — the smallest separate facts it
states — $a_1,\dots,a_m$:

$$
\text{groundedness}(s, D)
 = \frac{1}{m}\sum_{i=1}^{m}\Ind\big[a_i \text{ is entailed by } D\big]
$$ (eq:groundedness)

**Splitting a claim into atomic facts is the hard part**, and it is where
groundedness metrics differ from each other. Take a sentence that makes four
assertions, three of them supported. It scores 0.75 grounded, and for most
purposes it is wrong. In plain words: three true facts and one false one still
make a false sentence.

### 5.4 Why alignment increases confident fabrication

From {{eq:rlhf-optimal-policy}}, the aligned model reweights each response by the
exponential of its reward — higher-reward answers become much more likely. Let
$r$ be the learned reward. Consider two responses to a question the model cannot
answer:

$$
y_{\text{hedge}} = \text{"I'm not certain, but possibly X"},
\qquad
y_{\text{confident}} = \text{"X."}
$$

Human raters compare these without knowing the true answer. They prefer the
second. It is more useful *if it is correct*, and its wrongness cannot be seen at
the moment of comparison. So $r(y_{\text{confident}}) > r(y_{\text{hedge}})$ and

$$
\frac{\pi^*(y_{\text{confident}})}{\pi^*(y_{\text{hedge}})}
 = \frac{\pi_{\text{ref}}(y_{\text{confident}})}{\pi_{\text{ref}}(y_{\text{hedge}})}
 \exp\!\Big(\frac{r(y_{\text{confident}}) - r(y_{\text{hedge}})}{\beta}\Big)
 > \frac{\pi_{\text{ref}}(y_{\text{confident}})}{\pi_{\text{ref}}(y_{\text{hedge}})}
$$ (eq:alignment-confidence-shift)

$\square$

**Alignment steadily moves probability from hedged answers to confident ones.**
It does this because the rating data cannot tell confident-and-right from
confident-and-wrong. This is not a flaw in one particular RLHF setup. It follows
from comparing answers without knowing the truth. Think of a quiz show where the
judges cannot see the answer card: the contestant who sounds sure always wins.

### 5.5 Abstention

An abstention policy answers only when a confidence signal is above a threshold:

$$
\text{answer if } \kappa(x) > \tau,
\qquad
\text{coverage} = \Prob[\kappa > \tau],
\qquad
\text{risk} = \Prob[\text{wrong} \given \kappa > \tau]
$$ (eq:abstention)

**Raising $\tau$ lowers risk and also lowers coverage.** Here *risk* is the error
rate among the questions you do answer. The pairs of (coverage, risk) you can
reach form a curve. The useful question is not "what threshold?". It is **"what
risk can the next step in the process tolerate?"** That is a product decision,
and it then fixes $\tau$.

> IMPORTANT: {{ch:llm-next-token}} showed that confidence survives alignment as a
> *rank* and not as a *probability*. Higher confidence still means "more likely
> right", but the number itself is no longer a true probability. So you can
> trace the abstention curve by experiment. But you cannot compute the threshold
> from a target error rate without calibration. That is the practical
> consequence of {{eq:rlhf-optimal-policy}} for this chapter.

## 6. Mathematical Foundation

### 6.1 The risk–coverage tradeoff

Let $\kappa$ be a confidence signal. Suppose it ranks correct answers above wrong
ones with *AUC* $A$. (AUC is a score from 0.5, for random guessing, to 1, for a
perfect ranking.) Sort the questions by $\kappa$ and answer the top fraction
$c$:

$$
\text{risk}(c) = \frac{1}{c}\int_0^{c}\big(1 - \text{acc}(u)\big)\,\dd u
$$ (eq:risk-coverage)

where $\text{acc}(u)$ is the accuracy at rank position $u$ (as a fraction of the
way down the sorted list).

$\square$

**With a signal that ranks perfectly ($A = 1$), risk stays at zero until coverage
reaches the base accuracy.** You answer exactly the questions you get right. With
a useless signal ($A = 0.5$), risk stays at the base error rate whatever the
coverage. **The area between those two curves is what a confidence signal is
worth**, and you can measure it.

### 6.2 Why groundedness is not accuracy

A grounded statement follows from the source. If the source is wrong, a grounded
statement is wrong too:

$$
\text{grounded}(s, D) \wedge \neg\text{true}(D) \implies \neg\text{true}(s)
$$ (eq:grounded-not-true)

$\square$

**Groundedness measures faithfulness to a source, not truth.** For a RAG system
(retrieval-augmented generation, where the model answers from fetched documents),
that is usually what you want. The system's job is to report what the documents
say. But it means groundedness metrics cannot spot a wrong document. A system
with 100% groundedness on a pile of wrong documents is 100% wrong, and it reports
perfect scores. It is like a student who copies a textbook perfectly — including
its misprints.

### 6.3 Fabrication concentrates where the corpus is thin

Say an entity (a person, place, paper and so on) appears $n$ times in
pretraining. The model's estimate of facts about it gets less noisy as $n$
grows. Below some $n^*$, the model has seen too little to tell this entity apart
from similar ones. So {{eq:corpus-optimum}} puts its probability on the
*typical* pattern for entities of that kind.

$$
P(\text{fabrication}) \text{ decreasing in } n
$$ (eq:fabrication-vs-frequency)

**This predicts what we actually see.** Hallucination is rare for famous
entities and common for obscure ones, and the change between the two is gradual.
It also predicts that fabrications are *plausible*, not random. The model fills in
the typical pattern. That is why invented citations have real-looking author
names and real-looking journals. In plain words: if you have never met someone,
you guess they look like a typical person of their kind — and that is exactly
what the model does.

### 6.4 A worked abstention calculation

A system answers 10,000 questions with 82% accuracy. A confidence signal ranks
answers with AUC 0.78. The next step in the process needs ≤5% error (5% or
less).

At full coverage, risk is 18% — far too high. Sort by confidence and answer the
top $c$:

$$
c = 1.00 \Rightarrow \text{risk } 0.18,\quad
c = 0.60 \Rightarrow \text{risk } \approx 0.09,\quad
c \approx 0.40 \Rightarrow \text{risk } \approx 0.05
$$

**To reach 5% error, the system answers roughly 40% of questions.** The other 60%
must be passed to a person, put off, or refused. Whether that is acceptable is a
product question, not a modelling one.

`abstention-curve` computes this properly across signals of different quality.
The result is worth stating on its own: **keep accuracy fixed at 82%, change only
the confidence signal, and usable coverage moves from 0% to 85%.** A better signal
raises coverage at a fixed risk. That is often a better investment than a better
model. In plain words: knowing *when* you are right can be worth more than being
right more often.

## 7. Internal Mechanics

```mermaid {#fig:hallucination-pipeline caption="Where each mitigation acts. Retrieval supplies grounds, constraints fix format, grounding checks catch contradiction, and abstention catches the rest — and each addresses a different column of tbl:hallucination-types."}
graph TD
  A["question"] --> B{"grounds<br/>available?"}
  B -- no --> C["EXTRINSIC risk<br/>model fills the gap"]
  B -- yes --> D["retrieval supplies D<br/>ch:part-12"]
  D --> E["generate conditioned on D"]
  C --> E
  E --> F["decompose into claims<br/>eq:groundedness"]
  F --> G{"each claim<br/>entailed by D?"}
  G -- no --> H["INTRINSIC — flag or regenerate"]
  G -- yes --> I{"confidence<br/>above threshold?"}
  I -- no --> J["abstain / escalate"]
  I -- yes --> K["answer"]
  style C fill:#fde,stroke:#c69
  style H fill:#fde,stroke:#c69
  style K fill:#dfe,stroke:#5a5
```

**Temperature is a weak lever, and people reach for it first.** Lowering $T$
makes generation more predictable. That reduces how much fabrications *vary*,
not how *often* they happen. At $T=0$ the model still produces its most likely
continuation. For a question it cannot answer, that is still a fabrication.
**Temperature helps when the fabrication was a sampling accident, not when it was
the model's top choice.** {{eq:corpus-optimum}} says it is usually the top
choice.

**Why "say I don't know if you're unsure" partly works.** It shifts probability
toward ways of saying "I don't know" that already exist in the model's
distribution. That is {{eq:continuation-mixture}}'s reweighting again. But it
cannot give the model knowledge of *when* to be unsure. So it produces both
correct refusals and wrong ones, and you cannot control the ratio from the
prompt.

**Citation requirements work by making claims checkable.** Requiring every claim
to cite a span (an exact piece) of the source does not prevent fabrication. It
makes fabrication *detectable*. You can check that the cited span exists and
that it contains the claim. **That moves the problem from generation to
checking**, which is a much easier problem. It is {{ch:nlp-extraction}}'s
span-grounding argument in its most useful form.

**Self-consistency detects some fabrication.** You sample several answers and
check whether they agree. This works because fabrications are less stable than
knowledge. A model that knows a fact repeats it. A model filling a gap fills it
differently each time. It costs $n\times$ (n times the work). And it fails
exactly where {{eq:self-consistency-condition}} said it would: on *systematic*
error, where the model confabulates the *same* wrong thing every time.

**Why fabricated citations are the classic example.** They combine every
mechanism in this chapter. Citations are highly structured, so
{{eq:corpus-optimum}} has a very strong pattern to copy: author names, year,
journal, volume. They concern obscure entities, so
{{eq:fabrication-vs-frequency}} puts the model in its fill-in-the-pattern mode.
And they are *checkable*. That is why they became the public face of the problem,
while equally made-up prose went unnoticed. **The lesson is not that models are
especially bad at citations. It is that citations are especially easy to
catch.**

**Sycophancy is hallucination with a different trigger.** *Sycophancy* means
telling people what they want to hear. Suppose a user's question contains a false
premise — "why did the 2019 study find X?" The aligned model often accepts the
premise and builds on it. That is because {{eq:alignment-confidence-shift}}
rewards agreement just as it rewards confidence. Raters comparing an answer that
corrects the user with one that helps with the stated task tend to prefer the
second. **This is the same mechanism with a different symptom.** And any test set
whose questions all have true premises cannot see it — which is nearly every test
set.

**The measurement problem underneath all of this.** To detect hallucination, you
need to know the truth. That is exactly what you do not have when the model is
running. Every technique here is a *proxy* (a stand-in): agreement across
samples, support from a source, calibrated confidence. **None of them sees the
truth.** So a system's reported hallucination rate is always a rate measured
against a proxy.

That has an uncomfortable consequence for the whole chapter. You can only measure
a fix against the proxy it was designed to satisfy. So part of every improvement
is true by definition. A system tuned for groundedness becomes more grounded.
Whether it becomes more *truthful* is a separate question, and
{{eq:grounded-not-true}} says the metric cannot answer it. **The only way out is
an outside source of truth**: labelled data, a tool whose answers can be checked,
or a human. Each of those is expensive in exactly the way that made the model
attractive in the first place.

## 8. Implementation

Here is groundedness checking, with its limits made explicit.

```python {tier=A name=groundedness-check}
"""Checking claims against a source, and what the check cannot see."""

SOURCE = (
    "The Q3 board meeting is scheduled for Tuesday 14 November at 09:00 in "
    "the Bristol office. Attendance is mandatory for all directors. The "
    "agenda covers the budget review and the hiring plan."
)

CANDIDATES = {
    "Tuesday 14 November": ("grounded", "appears verbatim"),
    "09:00": ("grounded", "appears verbatim"),
    "Bristol office": ("grounded", "appears verbatim"),
    "Thursday 16 November": ("INTRINSIC", "contradicts the stated date"),
    "the London office": ("INTRINSIC", "contradicts the stated location"),
    "forty people attended": ("EXTRINSIC", "source says nothing about numbers"),
    "the CFO will present": ("EXTRINSIC", "source names no presenter"),
    "attendance is mandatory": ("grounded", "appears in substance"),
}


def substring_grounded(claim, source):
    """The cheapest possible check: does the claim's text appear in the source?
    This is ch:nlp-extraction's span-grounding idea at its simplest."""
    return claim.lower() in source.lower()


print(f"{'claim':<26} {'in source':>10} {'truth':<12} note")
for claim, (label, note) in CANDIDATES.items():
    found = substring_grounded(claim, SOURCE)
    print(f"{claim:<26} {str(found):>10} {label:<12} {note}")

detected = sum(1 for c, (l, _) in CANDIDATES.items()
               if not substring_grounded(c, SOURCE) and l != "grounded")
total_bad = sum(1 for _, (l, _) in CANDIDATES.items() if l != "grounded")
false_alarms = sum(1 for c, (l, _) in CANDIDATES.items()
                   if not substring_grounded(c, SOURCE) and l == "grounded")

print(f"\nsubstring check: flagged {detected}/{total_bad} bad claims, "
      f"{false_alarms} false alarms on good ones")
print("""
The substring check catches every fabricated claim here and also flags a
grounded one — 'attendance is mandatory' is supported in substance and not
verbatim. That is the method's shape: high recall on fabrication, poor
precision, because paraphrase is indistinguishable from invention to a string
match.

It is still worth doing. It costs a string search, it catches the fabrications
that matter most (invented specifics — names, dates, numbers), and its false
alarms are cheap to route to a stronger check.""")


# Equation (eq:groundedness): decomposition is where the difficulty lives.
SUMMARIES = {
    "faithful": [
        "The Q3 board meeting is on Tuesday 14 November.",
        "It will be held in the Bristol office.",
        "Attendance is mandatory for directors.",
    ],
    "one intrinsic error": [
        "The Q3 board meeting is on Thursday 16 November.",
        "It will be held in the Bristol office.",
        "Attendance is mandatory for directors.",
    ],
    "one extrinsic addition": [
        "The Q3 board meeting is on Tuesday 14 November.",
        "It will be held in the Bristol office.",
        "Roughly forty directors are expected to attend.",
    ],
}

# A stand-in entailment oracle. In production this is a model or a human;
# the point of the listing is what the SCORE does, not how entailment is judged.
ENTAILED = {
    "The Q3 board meeting is on Tuesday 14 November.": True,
    "It will be held in the Bristol office.": True,
    "Attendance is mandatory for directors.": True,
    "The Q3 board meeting is on Thursday 16 November.": False,
    "Roughly forty directors are expected to attend.": False,
}

print(f"\n{'summary':<24} {'claims':>7} {'grounded':>9} {'score':>7}")
for name, claims in SUMMARIES.items():
    ok = sum(ENTAILED[c] for c in claims)
    print(f"{name:<24} {len(claims):>7} {ok:>9} {ok / len(claims):>7.3f}")

print("""
Both faulty summaries score 0.667 — equation (eq:groundedness) cannot tell an
intrinsic contradiction from an extrinsic addition, and they need completely
different fixes. A groundedness score is a useful aggregate and a poor
diagnostic; the per-claim labels are what actually direct the work.""")
```

Now the abstention curve, which is the fix you can actually deploy:

```python {tier=A name=abstention-curve}
"""Risk against coverage. Equation (eq:risk-coverage), measured."""
import math

import numpy as np

rng = np.random.default_rng(0)
N = 20_000
BASE_ACCURACY = 0.82


def make_system(auc):
    """Answers with a given accuracy, plus a confidence signal of a given
    ranking quality. AUC 0.5 is useless, 1.0 is perfect."""
    correct = rng.random(N) < BASE_ACCURACY
    # Separation chosen to hit the target AUC for two Gaussians.
    sep = math.sqrt(2) * _probit(auc)
    conf = rng.normal(np.where(correct, sep, 0.0), 1.0)
    return correct, conf


def _probit(p):
    """Inverse normal CDF by bisection — no scipy dependency."""
    lo, hi = -6.0, 6.0
    for _ in range(80):
        mid = (lo + hi) / 2
        cdf = 0.5 * (1 + math.erf(mid / math.sqrt(2)))
        lo, hi = (mid, hi) if cdf < p else (lo, mid)
    return (lo + hi) / 2


def risk_at_coverage(correct, conf, coverage):
    """Answer the top `coverage` fraction by confidence; report the error rate."""
    k = max(int(coverage * len(conf)), 1)
    idx = np.argsort(-conf)[:k]
    return float(1 - correct[idx].mean())


print(f"base accuracy {BASE_ACCURACY:.0%}, so risk at full coverage is "
      f"{1 - BASE_ACCURACY:.0%}\n")
print(f"{'coverage':>10} " + " ".join(f"{'AUC ' + str(a):>10}"
                                       for a in (0.5, 0.7, 0.8, 0.9, 0.99)))
systems = {a: make_system(a) for a in (0.5, 0.7, 0.8, 0.9, 0.99)}
for cov in (1.0, 0.8, 0.6, 0.4, 0.2, 0.1):
    row = " ".join(f"{risk_at_coverage(*systems[a], cov):>10.3f}"
                   for a in (0.5, 0.7, 0.8, 0.9, 0.99))
    print(f"{cov:>10.0%} {row}")

print("""
The AUC=0.5 column is flat: a useless confidence signal means abstaining buys
nothing, because the questions you decline are no worse than the ones you keep.
Every other column falls with coverage, and the rate it falls at IS the value of
the confidence signal.""")

# The product question: what coverage does a risk budget buy?
TARGET_RISK = 0.05
print(f"\nrisk budget {TARGET_RISK:.0%} — what coverage is achievable?\n")
print(f"{'AUC':>6} {'max coverage':>14} {'questions answered':>20}")
for a in (0.5, 0.7, 0.8, 0.9, 0.99):
    correct, conf = systems[a]
    best = 0.0
    for cov in np.linspace(0.02, 1.0, 99):
        if risk_at_coverage(correct, conf, cov) <= TARGET_RISK:
            best = cov
    print(f"{a:>6.2f} {best:>13.0%} {int(best * N):>20,}")

print("""
This is the table to take to a product discussion, and the AUC column is the
one to read. A useless signal answers NOTHING within a 5% budget — every
question it would keep is as likely to be wrong as one it would decline. At AUC
0.8 the system answers 44% of questions; at 0.9 it answers 72%.

Note what that implies about where to invest. The model's accuracy is 82% in
every row — only the confidence signal changed, and it moved usable coverage
from 0% to 85%. Improving the SIGNAL raises coverage at fixed risk, and it is
frequently cheaper than improving accuracy: a well-calibrated 82% model is worth
far more here than a poorly-calibrated 86% one.""")
```

And the frequency effect, which predicts where fabrication gathers:

```python {tier=A name=fabrication-and-frequency}
"""Fabrication concentrates where the corpus was thin. Eq (eq:fabrication-vs-frequency)."""
import numpy as np

rng = np.random.default_rng(3)

# Entity frequency in a corpus is heavy-tailed (ch:nlp-preprocessing's Zipf).
N_ENTITIES = 6000
ranks = np.arange(1, N_ENTITIES + 1)
frequency = 1e7 / ranks ** 1.1


def fabrication_rate(n):
    """Decreasing in corpus frequency: below n*, the model fills in the
    typical pattern for entities of this kind rather than recalling."""
    n_star = 800.0
    return float(1 / (1 + (n / n_star) ** 0.8))


print(f"{'rank':>8} {'corpus mentions':>17} {'P(fabricate)':>14} "
      f"{'entity class'}")
CLASSES = [(1, "the most-discussed entities"), (10, ""), (100, ""),
           (500, ""), (2000, ""), (5000, "long tail")]
for r, note in CLASSES:
    n = frequency[r - 1]
    print(f"{r:>8,} {n:>17,.0f} {fabrication_rate(n):>14.3f}  {note}")

# What that means for an evaluation set's composition.
print(f"\n{'evaluation set':<32} {'mean P(fabricate)':>19}")
SETS = {
    "famous entities only (top 100)":    ranks[:100],
    "uniform over all entities":         ranks,
    "sampled by corpus frequency":       None,
    "long tail only (rank > 3000)":      ranks[3000:],
}
for name, sel in SETS.items():
    if sel is None:
        p = frequency / frequency.sum()
        sel = rng.choice(ranks, size=4000, p=p)
    rates = [fabrication_rate(frequency[r - 1]) for r in sel]
    print(f"{name:<32} {np.mean(rates):>19.3f}")

print("""
The same model has a fabrication rate varying by more than an order of magnitude
depending on which entities you evaluate it on — and 'sampled by corpus
frequency' looks excellent because it is dominated by entities the model has
seen thousands of times.

That is the measurement trap. A benchmark built from prominent entities
understates fabrication on exactly the queries where users encounter it, because
users ask about the things THEY care about, not the things the corpus discussed
most. Evaluation sets must be sampled from the traffic distribution, not from a
convenient one.""")
```

## 9. Practical Example

A team's document assistant makes things up. They plan to add retrieval. Whether
that helps depends entirely on which kind of fabrication they have. Finding out
takes an afternoon.

```python {tier=A name=mitigation-selection}
"""Which mitigation? It depends on the failure mix, which must be measured."""

# A hundred sampled bad outputs, classified by hand.
OBSERVED = {
    "intrinsic (contradicts the document)": 34,
    "extrinsic (unsupported addition)":     41,
    "wrong tool/argument value":             9,
    "malformed output":                      6,
    "correct but unhelpful":                10,
}

# What each mitigation addresses, and roughly how much of it.
MITIGATIONS = {
    "retrieval (add grounds)": {
        "extrinsic (unsupported addition)": 0.75},
    "citation requirement + span check": {
        "intrinsic (contradicts the document)": 0.70,
        "extrinsic (unsupported addition)": 0.40},
    "constrained decoding": {
        "malformed output": 1.00,
        "wrong tool/argument value": 0.35},
    "lower temperature": {
        "intrinsic (contradicts the document)": 0.15,
        "extrinsic (unsupported addition)": 0.10},
    "abstention at a confidence threshold": {
        "intrinsic (contradicts the document)": 0.30,
        "extrinsic (unsupported addition)": 0.45,
        "wrong tool/argument value": 0.30},
}

total = sum(OBSERVED.values())
print(f"{total} sampled failures\n")
print(f"{'failure class':<40} {'count':>7} {'share':>8}")
for k, v in sorted(OBSERVED.items(), key=lambda kv: -kv[1]):
    print(f"{k:<40} {v:>7} {v / total:>8.0%}")

print(f"\n{'mitigation':<38} {'failures removed':>18} {'share':>8}")
ranked = []
for name, effects in MITIGATIONS.items():
    removed = sum(OBSERVED.get(k, 0) * frac for k, frac in effects.items())
    ranked.append((name, removed))
for name, removed in sorted(ranked, key=lambda x: -x[1]):
    print(f"{name:<38} {removed:>18.1f} {removed / total:>8.0%}")

best = max(ranked, key=lambda x: x[1])
print(f"\nsingle best intervention: {best[0]} ({best[1] / total:.0%})")

# Combining, without double-counting.
print(f"\n{'stacked':<52} {'cumulative removed':>19}")
remaining = dict(OBSERVED)
cumulative = 0.0
for name, _ in sorted(ranked, key=lambda x: -x[1])[:3]:
    removed = 0.0
    for k, frac in MITIGATIONS[name].items():
        take = remaining.get(k, 0) * frac
        remaining[k] = remaining.get(k, 0) - take
        removed += take
    cumulative += removed
    print(f"{'+ ' + name:<52} {cumulative / total:>18.0%}")

print("""
Retrieval is the single best intervention HERE because extrinsic failures are
the largest class — and that was a measurement, not an assumption. On a failure
mix dominated by intrinsic contradiction it would be near the bottom of the
table, because retrieval supplies grounds and intrinsic failures already had
them.

The general rule: classify a hundred failures before choosing a mitigation. It
costs an afternoon and it is the difference between the top row of this table
and the bottom one.""")
```

> PRODUCTION TIP: Take a sample of a hundred failures and sort them using
> {{eq:hallucination-taxonomy}} before you build anything. Teams often add
> retrieval to fix contradiction problems. That is buying the wrong fix, at real
> expense.

## 10. Production Considerations

**Sort failures by type before fixing them.** {{tbl:hallucination-types}} — the
two types need different tools.

**Require citations for any claim that can have a source.** It turns generation
into checking, which is the easier problem.

**Trace the abstention curve on your own data.** {{eq:risk-coverage}} — and note
that improving the confidence signal often beats improving accuracy.

**Sample test sets from real traffic, not from famous examples.**
`fabrication-and-frequency` shows a tenfold difference (an order of magnitude)
between test sets of different make-up, for the same model.

**Do not rely on temperature.** It reduces how much fabrications vary, not how
often they happen ({{sec:7-internal-mechanics}}).

**Remember that groundedness is not truth.** {{eq:grounded-not-true}} — a system
that faithfully reports wrong documents scores perfectly.

**What to monitor:** the abstention rate, groundedness on a sampled set, citation
coverage (the fraction of claims with a source you can check), and the mix of
failure types over time. If the mix shifts, that is the signal that a fix has
stopped matching the problem.

## 11. Common Mistakes

**Beginners:**

*Treating hallucination as a bug.* {{eq:corpus-optimum}} — the training goal has
no term for truth.

*Lowering temperature to fix it.* That helps with sampling accidents, not with
the model's top choice.

*Believing "say I don't know" instructions work reliably.* They reweight
behaviour that already exists. They cannot give the model knowledge of when to
be unsure.

**Experienced practitioners:**

*Adding retrieval for an intrinsic problem.* The grounds were already there.

*Reporting groundedness as if it were accuracy.* {{eq:grounded-not-true}}.

*Testing on famous entities.* `fabrication-and-frequency` shows the measurement
trap.

*Setting an abstention threshold from a target error rate on an aligned model.*
Confidence survives alignment as a rank, not a probability
({{ch:llm-next-token}}). You must trace the curve by experiment.

*Expecting self-consistency to catch systematic fabrication.*
{{eq:self-consistency-condition}} — it detects instability, and a consistent
confabulation is stable.

*Testing only on questions with true premises.* Such a set cannot see
sycophancy, and sycophancy is the same mechanism as confident fabrication
({{sec:7-internal-mechanics}}).

## 12. Failure Modes

**Confident fabrication.** High confidence, wrong content. *Cause:*
{{eq:alignment-confidence-shift}}. *Detection:* needs the true answer or a
source.

**Believable invented details.** Real-looking names, dates and citations.
*Cause:* {{eq:fabrication-vs-frequency}} — the model fills in the typical
pattern. *Detection:* check details against a source. They are the easiest kind
to check, and the most damaging when missed.

**Faithfully reporting a wrong source.** *Detection:* no groundedness metric can
catch it ({{eq:grounded-not-true}}). You need quality control on the sources.

**Abstention going off after a model update.** *Symptom:* the abstention rate
changes even though the threshold did not. *Detection:* monitor the rate
directly.

**Over-optimistic test sets.** *Cause:* sampling that favours famous entities.
*Detection:* compare the fabrication rate on *head* entities (common, famous)
and *tail* entities (rare, obscure).

**Sycophantic agreement.** The model accepts a false premise in the user's
question. *Cause:* alignment rewards agreement. *Detection:* test with false
premises on purpose — which almost nobody does.

## 13. Alternatives

{#tbl:hallucination-mitigations caption="Mitigations by which failure class each addresses and what it costs. No row addresses everything, which is why the failure mix must be measured before choosing."}

| Mitigation | Addresses | Cost | Guarantee |
|---|---|---|---|
| Retrieval | extrinsic | index + prefill | none |
| Citation + span verification | intrinsic, some extrinsic | verification pass | detection |
| Constrained decoding | malformed only | negligible | structural |
| Abstention | both, by declining | coverage | risk bound |
| Self-consistency | unstable fabrication | $n\times$ | none |
| Lower temperature | sampling accidents | none | none |
| Fine-tuning on refusals | teaches the behaviour | training | none |
| Human review | everything | throughput | as good as the reviewer |

**What really differs.** Only abstention and constrained decoding give anything
like a guarantee. And both do it by *declining to produce*, not by producing
better output. Everything else just shifts a probability. **That is the honest
summary of the field.** No fix makes a model truthful. There are only fixes that
supply grounds, make claims checkable, or refuse.

## 14. Evaluation

**Measuring hallucination.** You must state three things, or the number means
nothing:

1. **Which type** — {{eq:hallucination-taxonomy}}, because the rates differ and
   the fixes differ.
2. **Against what source** — groundedness is measured relative to $D$, and
   {{eq:grounded-not-true}} means a wrong $D$ gives flattering scores.
3. **On what mix of entities** — `fabrication-and-frequency` shows a tenfold
   difference (an order of magnitude) depending on this choice.

**Measuring a fix.** Measure before and after, on the *same* sorted sample of
failures, and report the change for each type. An overall improvement can hide a
fix that helped one type and hurt another.

**The limit.** Every technique here measures against a proxy — a source, an
agreement, a confidence. **None of them sees the truth**, and a reported
hallucination rate is always a rate against a proxy. Saying which proxy you used
is the minimum for honesty. {{part:25}} turns this into a discipline.

## 15. Advanced Concepts

**Semantic entropy.** {{maturity:EMERGING}} You group sampled answers by meaning,
then compute entropy (a measure of spread) over the groups. This separates
"unsure how to phrase it" from "unsure what is true". For this purpose it is a
real improvement on entropy over single tokens.

**Self-evaluation.** {{maturity:EMERGING}} {{cite:kadavath2022}} — you ask the
model whether its answer is correct. That gives a second channel of information.
{{eq:two-uncertainties}} says a second channel is needed to estimate epistemic
uncertainty at all.

**Attribution and citation verification.** {{maturity:ESTABLISHED}} You require
citations to exact spans and check them mechanically. This is the most reliable
fix available for claims that can have a source. The work is done by
{{ch:nlp-extraction}}'s span extraction.

**Retrieval-augmented verification.** {{maturity:EMERGING}} You generate first.
Then you retrieve evidence for each claim and check that the evidence supports
it. It costs a second pass. It catches extrinsic fabrication that retrieval at
generation time missed.

**Training for calibrated refusal.** {{maturity:EMERGING}} You include "I don't
know" as a *rewarded* answer in the alignment data. This pushes directly against
{{eq:alignment-confidence-shift}}. It works, but it gives up helpfulness on
questions the model could have answered. That is why people apply it carefully.
Note that the trade is lopsided. A needless refusal is visible to the user. A
confident fabrication is not. So the cost of refusal *feels* bigger than it
really is.

**Knowledge cutoffs and fabrication about time.** {{maturity:ESTABLISHED}} A
model asked about events after its training cutoff has no grounds, by
definition. So {{eq:corpus-optimum}} does not just allow fabrication — it
guarantees it. This is the one case where you can predict the failure perfectly
in advance from the date in the question. That makes it the easiest to route
around. It is why time-sensitive questions are the classic trigger for retrieval
in {{part:12}}.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:fm-pretraining}}'s objective is {{eq:corpus-optimum}}, and it
has no term for truth. {{ch:fm-rlhf}}'s {{eq:rlhf-optimal-policy}} becomes
{{eq:alignment-confidence-shift}}. {{ch:llm-next-token}}'s
{{eq:two-uncertainties}} explains why the model cannot report its own ignorance.
Its finding that confidence is a rank, not a probability, is why abstention
thresholds must be traced by experiment. {{ch:nlp-extraction}}'s span grounding
is the strongest cheap defence. {{ch:llm-structured-output}} removes the
structural kind of failure entirely. {{ch:llm-function-calling}}'s argument
hallucination is this chapter's problem applied to actions.
{{ch:fm-datasets}}'s corpus make-up is what drives
{{eq:fabrication-vs-frequency}}.

**Forwards.** {{part:12}} presents retrieval as the systematic answer to
extrinsic hallucination, and {{ch:rag-failures}} lists where it does not work.
{{part:25}} turns hallucination evaluation into a discipline.
{{part:27}} deals with the consequences when confident fabrication reaches
decisions about people.

## 17. Exercises

**Beginner**

1. Why does the training objective allow hallucination?
2. Classify this: a summary states a figure the document does not mention. Which
   type is it, and which fix fits?
3. Why does lowering temperature help only partly?

**Intermediate**

4. Using {{eq:groundedness}}, score a four-claim summary that has one unsupported
   claim. Say what the score fails to tell apart.
5. Explain {{eq:alignment-confidence-shift}} in terms of what raters can and
   cannot see.
6. A system is 78% accurate and has a confidence signal with AUC-0.85. Estimate
   the coverage you can reach at 10% risk.

**Advanced**

7. Derive {{eq:risk-coverage}}, and describe the curves for $A=0.5$ and $A=1$.
8. Prove {{eq:grounded-not-true}}, and state what it means for RAG evaluation.
9. Explain why {{eq:fabrication-vs-frequency}} predicts that fabrications are
   plausible rather than random.

**Implementation**

10. Extend `groundedness-check` with an entailment model (a model that judges
    whether one text follows from another) instead of substring matching. Compare
    precision and recall on reworded claims.
11. Implement semantic entropy: sample $n$ answers, group them by meaning, and
    compare how well it detects fabrication against token entropy.
12. Build the abstention curve on a real labelled set. Find the threshold for a
    stated risk budget.
13. Implement the failure-sorting pipeline from `mitigation-selection`, and run
    it on a sample of your own system's errors.

**Reasoning**

14. Your groundedness score is 0.98, and users report wrong answers. Give three
    explanations.
15. Explain why no fix makes a model truthful, and what the available fixes
    actually do.

## 18. Interview Questions

**Beginner**

1. What is hallucination, and why does it happen?
2. What is the difference between intrinsic and extrinsic hallucination?
3. Does lowering temperature fix it?

**Intermediate**

4. Why does alignment increase confident fabrication?
5. What does a groundedness score measure, and what does it miss?
6. How would you build an abstention policy?

**Senior**

7. Your system makes things up. Walk through choosing a fix.
8. How would you measure hallucination honestly?
9. Why is improving the confidence signal sometimes better than improving
   accuracy?

**Systems**

10. Design citation checking for a document assistant.
11. What would you monitor to spot a rising hallucination rate before users
    report it?

## 19. Research Questions

**Can calibrated refusal be trained without losing helpfulness?**
{{eq:alignment-confidence-shift}} says rating data pushes toward confidence.
Rewarding refusals pushes back. Measure the trade-off: how accurate the refusals
are, against how much helpfulness is lost, depending on how refusals are
rewarded.

**Does self-evaluation survive alignment?** {{cite:kadavath2022}} measured a
second channel. But raters also prefer confident self-assessments, so the same
pressure applies. Whether that channel gets worse in the same direction can be
tested. The answer would decide how much you can rely on it.

**Can you predict fabrication from how often things appear in the corpus?**
{{eq:fabrication-vs-frequency}} is a plausible model.
Test it directly on an open corpus, where you can count how often each entity
appears. If it holds with real numbers, you could estimate fabrication risk in
advance for a given question.

**What is the best way to split claims for {{eq:groundedness}}?** The metric is
sensitive to how a piece of text is split into atomic claims, and different
implementations disagree. Measure that sensitivity. Right now it makes
groundedness numbers impossible to compare across papers.

## 20. Chapter Summary

Hallucination follows from the training objective. {{eq:clm-loss}} pushes the
model toward the corpus's conditional distribution {{eq:corpus-optimum}}, which
has no term for truth. And because cross-entropy is proper, hedging where the
corpus was confident *raises* the loss. **The model is doing what it was built to
do.** That is why "confabulation" is the better word, and why this way of
thinking matters for engineering.

**The type of failure decides the fix.**
{{eq:hallucination-taxonomy}}: intrinsic hallucination contradicts a source you
supplied, and you can check it against that source. Extrinsic hallucination
claims what the source does not cover, and you cannot. **Retrieval fixes
extrinsic hallucination and does nothing for intrinsic**, where the grounds were
already present. Adding retrieval to fix a contradiction problem is the most
common misapplied fix in the field. `mitigation-selection` shows the ranking of
fixes flipping completely as the mix of failures changes. That is why a hundred
sorted failures must come before any building.

**Alignment increases confident fabrication, and this can be proved.**
{{eq:alignment-confidence-shift}}: raters comparing a hedged answer with a
confident one cannot see which is correct. So they prefer the confident one, and
{{eq:rlhf-optimal-policy}} shifts probability toward it. This is not a coding
flaw. It follows from comparing answers without knowing the truth.

**Groundedness is faithfulness, not truth** {{eq:grounded-not-true}}. A system
that reports wrong documents perfectly gets a perfect score. And
{{eq:fabrication-vs-frequency}} predicts two things. It predicts where
fabrication gathers: in the *long tail* of rare entities. And it predicts why
fabrication is *plausible* rather than random: the model fills in the typical
pattern for entities of that kind. That creates a measurement trap, which
`fabrication-and-frequency` puts numbers on. The same model's fabrication rate
changes by an order of magnitude (about ten times) depending on which entities
are in the test set.

Finally, the honest summary of the field. Only abstention and constrained
decoding offer anything like a guarantee, and both work **by declining to
produce**. Everything else shifts a probability. No fix makes a model truthful —
there are only fixes that supply grounds, make claims checkable, or refuse.

## 21. Further Reading

Read {{cite:ji2023survey}} for the taxonomy, which is the idea this chapter is
organised around. Read §2 and §3. The survey covers many kinds of text
generation, and that breadth is useful. It shows the intrinsic/extrinsic split
holding outside the LLM setting, where it only became popular later.

Read {{cite:kadavath2022}} for self-evaluation. Read it as a paper about a
*second channel*, not about accuracy. That way of reading it is what links it to
{{eq:two-uncertainties}}.

{{cite:guo2017calibration}} from {{ch:llm-next-token}} is worth another look
here. Abstention depends entirely on a confidence signal, and the quality of
that signal is a calibration question before it is a hallucination question.

Read {{cite:lee2022dedup}} for the corpus side of
{{eq:fabrication-vs-frequency}}. Memorisation and fabrication are two ends of the
same frequency scale: things seen very often get memorised, things seen rarely
get made up. The two bodies of research rarely make this connection.

**Where to go next:** {{ch:llm-long-context}} takes up a related failure that is
often wrongly diagnosed as hallucination: a model that has the evidence in its
context and does not use it.
