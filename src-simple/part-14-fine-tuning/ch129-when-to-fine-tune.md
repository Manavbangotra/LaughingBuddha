---
id: ft-when
number: 129
part: XIV
tier: full
status: draft
requires: [fm-what-they-are, fm-instruction-tuning, llm-prompting, rag-why,
           llm-routing]
provides: [adaptation-ladder, adaptation-tco, churn-penalty,
           format-versus-facts, fine-tuning-decision-rule, adapter-as-delta]
citations: [zhou2023lima, hu2021lora, biderman2024loralearnsless,
            wang2023selfinstruct, lewis2020rag, ouyang2022]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Place prompting, few-shot, retrieval and fine-tuning on one **adaptation
   ladder**, and say what each rung buys you.
2. Compute the total cost of owning a fine-tune, including the cost that
   everyone leaves out. Then find the break-even query volume: the number of
   queries at which fine-tuning starts to pay off.
3. Show that **churn — how often the requirements change — usually decides the
   answer, not volume**, and by how much.
4. Show, from a single training run, that fine-tuning teaches **format**
   reliably and teaches **facts** not at all.
5. State the decision rule that the next eight chapters of this part will refine.

## 2. Why This Matters

Fine-tuning is the most over-prescribed fix in applied AI. *Fine-tuning* means
training an existing model a little more on your own examples, so that its
weights (the numbers it learned) change. People reach for it whenever a model is
not doing what they want. It is usually not the right tool. Prompting is cheaper.
Retrieval (looking up facts and handing them to the model) is the correct tool
for facts. And very often, the real problem is that nobody has written down what
"what they want" actually means.

**Research papers cannot help you here, because a fine-tuning paper fine-tunes by
design.** Nobody publishes *we tried prompting and it was fine*. So the published
evidence leans, every time, toward the very fix this chapter exists to talk you
out of most of the time.

In plain words: you only hear from the people who used the expensive tool. You
never hear from the people who solved it with a cheap one.

Two measurements make the case. {{sec:9-practical-example}} puts prices on the
ladder. When requirements never change, fine-tuning breaks even at **61,111
queries a year**. When they change every week, the break-even jumps to
**1,944,667**. That is a factor of **32**, and it is caused by something that has
nothing to do with machine learning. **People usually argue the decision on cost
per query, where fine-tuning wins. The decision is usually settled by churn,
where it often loses.**

The second measurement separates what fine-tuning can teach from what it cannot,
using the same training run. A format rule carried over to new, unseen inputs at
**1.000**: perfect accuracy. A fact about a key the model had not seen scored
**0.058**, against a chance rate of **0.040**. That is essentially guessing, and
it stayed flat at every amount of training.

**Not "worse". Not "needs more data". Stuck at chance, for good**, because there
is no rule to learn and carry over. That one table is the argument for why
{{part:12}} exists. It is also the argument for the decision rule this chapter
ends on.

{{maturity:ESTABLISHED}} All four rungs of the ladder are well established. What
has changed recently is the *cost* of the top rung ({{cite:hu2021lora}}). That
shifts the point where fine-tuning starts to pay, but it does not change the
shape of the decision.

## 3. Prerequisites

You need {{ch:fm-what-they-are}} for {{eq:adaptation-information-ratio}}. It
explains why adapting a model cannot add much that is truly new.
{{ch:fm-instruction-tuning}} tells you what the SFT stage (supervised
fine-tuning) does. {{ch:llm-prompting}} covers the rung below fine-tuning.
{{ch:rag-why}} covers the rung beside it. It also covers the choice between
knowledge stored in the weights (*parametric*) and knowledge stored outside them
(*non-parametric*). This chapter comes back to that choice from the weights'
side. {{ch:llm-routing}} gives you the habit of modelling costs.

## 4. Intuitive Explanation

### The ladder

There are four ways to change what a model does. Here they are in order, from
the least commitment to the most:

| Rung | Changes | Reversible in | Per-query cost |
|---|---|---|---|
| **prompt** | instructions | seconds | tokens, every call |
| **few-shot** | + examples | seconds | more tokens, every call |
| **retrieve** | + fetched context | minutes | tokens + a retrieval |
| **fine-tune** | the weights | a training run | **nothing** |

A *few-shot* prompt is one that includes a few worked examples. *Tokens* are the
small chunks of text a model reads, and you pay for each one.

**Read the last two columns together, because they hold the whole trade.** You
pay for the first three rungs on every query, forever. You pay for the fourth
once. And then you pay for it again every time the requirement changes.

In plain words: the first three are like renting. Fine-tuning is like buying a
house. Buying is cheaper in the long run, unless you keep having to move.

### The term nobody budgets

When people compare fine-tuning with prompting, they compare **the token cost of
each query**. Fine-tuning wins that comparison by about a factor of ten. The
comparison is correct, but it is incomplete, because it measures the wrong
thing.

**A prompt change costs an edit and a test run. A weight change costs a
release.** A release means retraining, re-evaluating, and checking that the new
model did not break some behaviour that nobody was testing for. The retraining is
the cheap half.

So the real comparison has two variables:

$$ \text{fine-tuning wins} \iff \text{volume is high} \;\textbf{and}\; \text{requirements are stable} $$

In plain words: fine-tuning wins only when you have a lot of queries *and* the
requirements stay put. {{sec:9-practical-example}} shows that the second condition
alone moves the break-even point by 32×. **Before you run a training job, count
how many times last year someone changed what the system was supposed to do.**

### What fine-tuning actually teaches

The other half of the decision is about what the model can learn, not what it
costs. And it has a sharper answer than "fine-tuning helps a bit".

> **A format is a rule.** "Answer in JSON", "always cite", "refuse this
> category" — these depend on the *kind* of request, not on what it says. Show
> the model each kind a few times and it has learned the rule. The rule then
> applies to every future input.
>
> **A fact is a lookup.** "Customer 8812's plan is Enterprise." No rule links
> one customer to the next. So learning four hundred of them tells the model
> nothing about the four hundred and first.

In plain words: a format is like learning that every letter starts with "Dear".
A fact is like learning one friend's phone number. Knowing a hundred numbers does
not help you guess the next one.

{{sec:9-practical-example}} measures both on one training run. Format carries
over to unseen inputs at **1.000**. Facts about unseen keys stay at **chance** at
every training budget. **Adding data does not move the second column**, because
what you are asking for is simply not in the data.

**That is why {{cite:zhou2023lima}} could align a model with only a thousand
examples.** Instruction tuning is mostly about format, and format is cheap to
teach. It is also why every new fact needs another training run. That repeated
cost is the churn term that decides the economics.

### The rule this part will qualify

$$ \textbf{Fine-tune behaviour. Retrieve facts.} $$

Eight chapters follow. Each one adds a condition or a nuance to this rule. LoRA
changes the cost ({{ch:ft-lora}}). Preference optimisation changes what
"behaviour" can mean ({{ch:ft-preference}}). Merging changes what you can do with
the result ({{ch:ft-merging}}). **None of them overturns the rule.**

## 5. Formal Explanation

### 5.1 The ladder, formally

Each rung is a different place to put the information that adapts the model:

$$ \underbrace{f_\theta(\text{prompt} \Vert x)}_{\text{in the context}} \qquad\text{versus}\qquad \underbrace{f_{\theta + \Delta}(x)}_{\text{in the weights}} $$ (eq:adaptation-ladder)

Here f is the model with weights theta, and x is the input. On the
left, you add extra text to the input. On the right, you change the weights.

**{{eq:adaptation-ladder}} is the whole distinction.** Context is paid per query,
you can change it at any time, and you can read it. Weights are paid for once and
spread over all queries (*amortised*), they are fixed, and you cannot read them
in any useful way (*opaque*). Everything else follows from that.

Notice what the right-hand side contains: a **delta**, $\Delta$. A delta is the
change to the weights. That object has a structure this part will spend several
chapters on. It has a rank ({{ch:ft-lora}}): how many independent directions it
changes. It has an algebra ({{ch:ft-merging}}): you can add and subtract deltas.
And it has a size that decides how much of $\theta$ it overwrites
({{ch:ft-training-config}}).

### 5.2 Total cost of ownership

$$ C(\text{mode}) = \underbrace{c_q(\text{mode}) \cdot V}_{\text{per query}} + \underbrace{F(\text{mode}) + n_{\text{changes}} \cdot r(\text{mode})}_{\text{per change}} $$ (eq:adaptation-tco)

Here $V$ is the number of queries a year, and $r$ is the rework cost for each
change in the requirements. In words: total cost equals the cost per query times
the number of queries, plus a fixed cost, plus the number of changes times the
cost of each change.

The imbalance that decides everything is this:

$$ c_q(\text{fine-tune}) \ll c_q(\text{prompt}), \qquad r(\text{fine-tune}) \ggg r(\text{prompt}) $$ (eq:cost-asymmetry)

In plain words: per query, fine-tuning is much cheaper. Per change, it is far,
far more expensive. The triple "much greater than" sign is there to stress just
how large that gap is.

### 5.3 The break-even volume

Set the cost from {{eq:adaptation-tco}} for fine-tuning equal to the cost of the
best alternative, and solve for the volume:

$$ V^{*} = \frac{F_{\text{ft}} + n_{\text{ch}}\,r_{\text{ft}} - n_{\text{ch}}\,r_{\text{alt}}}{c_q(\text{alt}) - c_q(\text{ft})} $$ (eq:breakeven-volume)

**$V^*$ grows in a straight line with the number of changes.** The slope is
$r_{\text{ft}}/\Delta c_q$, which is the rework cost of a fine-tune divided by
the per-query saving. The rework cost $r_{\text{ft}}$ is a training run *plus
rebuilding the evaluation*. The per-query saving $\Delta c_q$ is only a fraction
of a token price. A big number divided by a small one is a very big number, so
the slope is steep:

$$ \frac{\partial V^{*}}{\partial n_{\text{ch}}} = \frac{r_{\text{ft}} - r_{\text{alt}}}{c_q(\text{alt}) - c_q(\text{ft})} $$ (eq:churn-penalty)

In plain words: every extra change per year pushes the break-even volume up by a
lot. {{sec:9-practical-example}} measures $V^*$ going from **61,111 → 1,944,667**
as the changes go from 0 to 52 a year (from never to every week).

### 5.4 Why format generalises

Split the target output into two parts. One part depends only on the request
*type* $t$. The other depends only on the *key* $k$ (for example, which customer
is being asked about):

$$ y = \big(g(t),\; h(k)\big) $$ (eq:target-decomposition)

Take the first part. Training covers all $|T|$ request types, and $|T|$ is small.
So the learned rule $\hat g$ is defined everywhere the model will be used:

$$ \Prob[\hat{g}(t) = g(t)] \to 1 \text{ for all } t, \text{ including inputs with unseen } k $$ (eq:format-generalises)

**Generalising here is not an achievement. It is the absence of any
generalisation problem.** Every possible input to the rule was already covered in
training.

In plain words: if there are only six kinds of request and you practise all six,
there is no "new" kind left to surprise you.

### 5.5 Why facts do not

Now take the second part. The lookup $h$ is arbitrary. Knowing $h$ on a training
set of keys $K$ tells you nothing about it anywhere else. Formally, the mutual
information (how much one thing tells you about another) is zero:

$$ I\big(h(k_{\text{new}});\, \{h(k)\}_{k \in K}\big) = 0 \quad \text{for } k_{\text{new}} \notin K $$ (eq:facts-do-not-generalise)

so

$$ \Prob[\hat{h}(k_{\text{new}}) = h(k_{\text{new}})] = \tfrac{1}{|V|} \quad \text{regardless of } |K| $$ (eq:fact-chance-floor)

Here the size of V is the number of possible values. The chance of guessing right is one
over that number, however big the training set is.

**{{eq:fact-chance-floor}} has no term for data size.** Measured: 0.058, against
a chance rate of 0.040. It stayed the same across a 256-fold increase in training
data.

This is {{ch:fm-what-they-are}}'s {{eq:adaptation-information-ratio}} made
concrete. Adaptation carries little information. What little it carries is best
spent on a rule that applies everywhere. It is wasted on a table where each entry
applies only once.

### 5.6 The decision rule

Now combine {{eq:breakeven-volume}} with the split between rules and facts:

$$ \text{fine-tune} \iff \underbrace{V > V^{*}(n_{\text{ch}})}_{\text{economics}} \;\wedge\; \underbrace{\text{the requirement is a rule}}_{\text{capability}} $$ (eq:fine-tuning-decision)

**Both conditions must hold, not just one.** A stable system with high volume
should still use retrieval if its requirement is a table of facts. A requirement
shaped like a rule should still be a prompt if the volume is low.

## 6. Mathematical Foundation

### 6.1 The break-even, worked

Take these numbers. A query costs 1.150 with a prompt and 0.250 with a fine-tuned
model. One fine-tuning run plus its evaluation costs 55,000. Each requirement
change costs 60% of that again in rework. Then:

$$ V^{*}(0) = \frac{55{,}000}{1.150 - 0.250} = 61{,}111 $$ (eq:breakeven-worked)

This matches the measurement exactly. In plain words: each query saves 0.9, so
you need 61,111 queries to earn back the 55,000. At 52 changes a year:

$$ V^{*}(52) = \frac{55{,}000 + 52(0.6)(55{,}000) - 52(400)}{0.900} = 1{,}944{,}667 $$

**That is a factor of 32.** Most of the top of the fraction is the rework term:
52 changes, each costing 60% of 55,000. The prompt's own small change cost (400
per change) is subtracted.

> **MATH NOTE:** The rework fraction of 0.6 is the number doing most of the work
> here. You should question it, not just accept it. It is not the cost of the
> training job, which is usually the small part. It is the cost of rebuilding and
> rerunning the evaluation that proves the new weights did not break something
> nobody was testing for. Teams with no such evaluation have $r$ near zero. But
> they *also* have no idea whether their fine-tune broke anything. That is a
> worse position than the one this model prices.

### 6.2 Why the format column is flat at 1.000

Say there are $|T| = 6$ request types and $|F| = 4$ formats. A training set of
$n$ examples covers every type with this probability:

$$ \Prob[\text{all types seen}] = 1 - \sum_{i} (-1)^{i+1}\binom{|T|}{i}\left(1 - \tfrac{i}{|T|}\right)^{n} \approx 1 \text{ for } n \gtrsim 30 $$ (eq:coupon-coverage)

This is the *coupon collector* problem: how many random draws until you have
collected every kind at least once. With only six kinds, about thirty draws are
enough.

**At the smallest budget in the experiment, the model has already seen every type
hundreds of times.** So format accuracy is 1.000 not because the model
generalised well. It is 1.000 because there was nothing left to generalise to. The
coupon collector finished long ago.

**That is the honest reading, and it is also the useful one.** Format is cheap
exactly because the set of cases is small and you can list them all. A "format"
with thousands of different cases is not a format. It is a table, and it will
behave like the second column.

### 6.3 The fact column's floor

With $|V| = 25$ possible values, chance is 1 in 25, or 0.040. On unseen keys the
measured accuracies were 0.029, 0.045, 0.041, 0.034 and 0.058 across the
experiment. They are scattered around chance, with no upward trend.

Meanwhile, accuracy on *seen* keys rises from 0.079 → 0.473. That is memorising,
behaving the way memorising always does: slow, limited by capacity, and needing
lots of repetition.

$$ \frac{\partial\,\text{acc}_{\text{seen}}}{\partial n} > 0, \qquad \frac{\partial\,\text{acc}_{\text{unseen}}}{\partial n} = 0 $$ (eq:memorise-not-generalise)

In plain words: more data raises accuracy on keys the model has seen, and does
nothing at all for keys it has not.

**{{eq:memorise-not-generalise}} is the pattern to learn to spot.** Suppose your
fine-tune's held-out accuracy (accuracy on data it never trained on) stays flat
while training accuracy climbs. Then you are not under-trained, and you do not
need more data. **You are asking the model to learn something that has no
structure to learn.**

## 7. Internal Mechanics

```mermaid {#fig:adaptation-ladder caption="The ladder, with the decision variables on the edges. Moving down costs more to change and less to run (eq:cost-asymmetry). The horizontal split is the one that matters more: rules go left into the weights, facts go right into the context, and eq:fine-tuning-decision requires both conditions before the bottom-left box is correct."}
flowchart TB
    Q["a model that is not<br/>doing what you want"] --> W{"is the requirement a<br/>RULE or a FACT?"}
    W -->|"fact"| R["retrieve<br/>(Part XII)"]
    W -->|"rule"| V{"volume x stability<br/>past break-even?<br/>(eq:breakeven-volume)"}
    V -->|"no"| P["prompt, then few-shot"]
    V -->|"yes"| F["fine-tune"]
    P -.->|"cheap to change,<br/>paid every call"| P
    F -.->|"free to run,<br/>paid every change"| F
    R -.->|"new facts need<br/>no training"| R
```

The diagram above is the ladder as a decision. The first question is whether the
requirement is a rule or a fact. Facts go to retrieval. Rules go on to a second
question about volume and stability.

### 7.1 What each rung is genuinely for

| Rung | Genuinely good at | Genuinely bad at |
|---|---|---|
| prompt | behaviour, tone, constraints, iteration speed | consistency under load, token cost |
| few-shot | format demonstration, edge cases | context budget, and it degrades with count |
| retrieve | facts, freshness, attribution, access control | changing *how* the model behaves |
| fine-tune | format, style, refusal policy, output schema | facts, freshness, anything that changes weekly |

**Retrieval and fine-tuning complete each other. They are not rivals.** Retrieval
cannot make a model answer in your house style. Fine-tuning cannot tell it what is
in stock today. A system that needs both should use both, and most systems do.

### 7.2 Things fine-tuning is blamed for and does not fix

- **"The model doesn't know our products."** This is a fact problem. Use
  retrieval.
- **"It hallucinates."** (It makes things up.) Fine-tuning on correct answers
  teaches the *shape* of a confident answer. That can make the problem worse
  ({{ch:llm-hallucination}}).
- **"It's too slow."** Fine-tuning a smaller model can really help. But the
  cascade from {{ch:llm-routing}} (try a cheap model first, and pass hard cases to
  a bigger one) usually helps more, and sooner.
- **"The output format is inconsistent."** This one fine-tuning does fix, and
  fixes well. But you can also fix it with constrained decoding
  ({{ch:llm-structured-output}}), which forces the output into a set shape, at no
  training cost.

**Three of those four are not fine-tuning problems, and the fourth has a cheaper
fix.** That is roughly what the mix of real requests looks like in practice.

### 7.3 What to do before deciding

1. **Write the evaluation first.** If you cannot measure what is wrong, you
   cannot tell whether any rung fixed it. And you will pay $r_{\text{ft}}$ on
   every change without knowing what you got for it.
2. **Try the prompt properly.** Not one attempt. Do a structured pass using the
   techniques in {{ch:llm-prompting}}, and measure it on the evaluation.
3. **Classify the requirement.** Is it a rule or a fact
   ({{eq:target-decomposition}})? This takes ten minutes and settles most cases.
4. **Count last year's requirement changes.** That number is $n_{\text{ch}}$. It
   moves the answer more than anything else you will measure.

### 7.4 The conversation this chapter is really about

A request to fine-tune rarely arrives as a technical proposal. It arrives as
*"the model isn't good enough — can we train it on our data?"*. That one
sentence packs a diagnosis and a cure together, and skips the measuring step in
between.

The useful response is not to argue about fine-tuning. It is to split the
sentence into its three claims and check each one. **What exactly is it getting
wrong? Is that a rule or a fact? And how do we know the prompt cannot already fix
it?** In practice, the first question is where things get stuck. "Not good
enough" has usually never been written down as something a measurement could
confirm or disprove.

That is a technical objection, not a matter of process or paperwork. If the
problem is not stated precisely enough to measure, you cannot apply
{{eq:target-decomposition}}. {{eq:adaptation-tco}} has nothing to divide by. And
the fine-tune, if it happens, will be judged by whether it *feels* better. No
amount of training can reliably meet that standard. **The evaluation is not a
gate in front of the work. It is what makes the work possible to judge at all.**

## 8. Implementation

The first listing puts prices on each rung of the ladder. It includes the
maintenance cost that people usually forget. It then finds the break-even volume
for several rates of change.

```python {tier=A name=adaptation-ladder-cost}
"""The adaptation ladder, priced -- including the term everyone leaves out.

Four ways to make a model do what you want, in increasing order of commitment:

  PROMPT      write instructions into every request. Free to change, and you pay
              for those tokens on every call forever.
  FEW-SHOT    add examples to every request. Better behaviour, more tokens.
  RETRIEVE    fetch relevant context per query (Part XII). Handles facts, adds a
              retrieval call.
  FINE-TUNE   move the weights. No per-request overhead at all, one large
              up-front cost -- and a MAINTENANCE cost nobody budgets for
              (eq:adaptation-tco).

The first three are priced per query and the fourth is priced per CHANGE, so the
comparison depends on two numbers: how many queries you serve, and how often the
requirement moves. This listing computes the crossover in both.
"""
import numpy as np

# Token prices in arbitrary but consistent units.
P_IN = 1.0                     # cost per 1k input tokens
BASE_TOKENS = 250              # the actual question
PROMPT_TOKENS = 900            # instructions repeated every call
FEWSHOT_TOKENS = 2600          # instructions + eight examples
RAG_TOKENS = 2200              # instructions + retrieved chunks
RAG_RETRIEVAL = 0.15           # the retrieval call itself, per query

TRAIN_COST = 40_000.0          # one fine-tuning run
EVAL_COST = 15_000.0           # building and running the eval that says it worked
CHANGE_REWORK = 0.6            # fraction of train+eval repaid on each change


def per_query(mode):
    if mode == "prompt":
        return (BASE_TOKENS + PROMPT_TOKENS) / 1000 * P_IN
    if mode == "few-shot":
        return (BASE_TOKENS + FEWSHOT_TOKENS) / 1000 * P_IN
    if mode == "retrieve":
        return (BASE_TOKENS + RAG_TOKENS) / 1000 * P_IN + RAG_RETRIEVAL
    return BASE_TOKENS / 1000 * P_IN          # fine-tuned: no overhead


def total(mode, queries, changes):
    """eq:adaptation-tco: per-query cost times volume, plus per-change cost
    times churn. Only fine-tuning has a meaningful second term."""
    variable = per_query(mode) * queries
    if mode == "fine-tune":
        fixed = TRAIN_COST + EVAL_COST + changes * CHANGE_REWORK * (TRAIN_COST + EVAL_COST)
    else:
        # Changing a prompt is not free either -- someone edits and re-tests it.
        fixed = changes * 400.0
    return variable + fixed


MODES = ("prompt", "few-shot", "retrieve", "fine-tune")
VOLUMES = (10_000, 100_000, 1_000_000, 10_000_000)
CHANGES = (0, 2, 12, 52)

print("cost per query, before any fixed cost:")
for m in MODES:
    print(f"   {m:<12}{per_query(m):>8.3f}")
print(f"\none fine-tuning run costs {TRAIN_COST + EVAL_COST:,.0f} "
      f"(training + the eval that proves it worked)")
print(f"each requirement change repays {CHANGE_REWORK:.0%} of that\n")

for changes in CHANGES:
    label = {0: "requirements never change", 2: "2 changes/year",
             12: "monthly changes", 52: "weekly changes"}[changes]
    print(f"--- {label} ---")
    print(f"{'queries/year':>14}" + "".join(f"{m:>14}" for m in MODES)
          + f"{'winner':>12}")
    for v in VOLUMES:
        costs = {m: total(m, v, changes) for m in MODES}
        win = min(costs, key=costs.get)
        print(f"{v:>14,}" + "".join(f"{costs[m]:>14,.0f}" for m in MODES)
              + f"{win:>12}")
    print()

# Where does fine-tuning start winning, as a function of churn?
# (eq:breakeven-volume, found by bisection rather than the formula so the two
# can be checked against each other.)
print(f"{'changes/year':>14}{'break-even query volume':>26}")
print("-" * 41)
be = {}
for changes in (0, 1, 4, 12, 26, 52):
    lo, hi = 1.0, 1e12
    for _ in range(80):
        mid = (lo + hi) / 2
        best_other = min(total(m, mid, changes) for m in MODES if m != "fine-tune")
        if total("fine-tune", mid, changes) < best_other:
            hi = mid
        else:
            lo = mid
    be[changes] = hi
    print(f"{changes:>14}{hi:>26,.0f}")

print(f"""
The per-query table at the top is where the intuition for fine-tuning comes from,
and it is correct as far as it goes: a fine-tuned model carries no instructions,
no examples and no retrieved context, so its marginal cost is the question alone.
Against few-shot prompting that is a factor of about ten per call, and at high
volume a factor of ten is the whole argument.

Read down the volume rows in the first block and that argument holds. With
requirements that never change, fine-tuning overtakes the alternatives somewhere
in the hundreds of thousands of queries and wins decisively above that. If you
serve a stable, high-volume workload, the case is not close.

Now read across the blocks, because the churn dimension is the one that is
usually missing from the decision. Every requirement change repays a large
fraction of the training and evaluation cost -- not because retraining is
technically hard, but because the EVAL has to be rebuilt and rerun to establish
that the new model did not break the previous behaviour. A prompt change costs an
edit and a test run. A weight change costs a release.

The break-even table makes that concrete. With no churn the crossover sits at
{be[0]:,.0f} queries a year -- a modest system clears it. At weekly changes it is
{be[52]:,.0f}, a factor of {be[52]/be[0]:.0f} higher, and for many real systems
that is past any volume they will ever see. Same technique, same model, same cost
per token, and the recommendation inverts on a variable that has nothing to do
with machine learning.

Which is the practical point of this listing. The fine-tuning decision is usually
argued on per-query cost, where fine-tuning wins, and it is usually DECIDED by
churn, where it often loses. Before running a training job, write down how many
times last year someone changed what the system was supposed to do. That number,
not the token price, is the one that decides.

Two things this model deliberately understates, both in fine-tuning's disfavour.
It does not price the risk that a fine-tune regresses behaviour nobody was
testing for (ch:ft-training-config), and it does not price the fact that a
prompt can be rolled back in seconds while a model cannot. Include those and the
break-even volumes rise further.""")
```

The first listing answers *whether it is worth it*. The second answers *what it
can teach*. That question usually decides the matter before cost even comes up.

```python {tier=A name=format-versus-facts}
"""Fine-tuning teaches format reliably and facts unreliably. The same run shows both.

ch:fm-what-they-are argued that adaptation carries far less information than
pretraining, so a fine-tune cannot install much that is new. This listing makes
the distinction sharper than "less": it separates what fine-tuning teaches into
two kinds and shows they behave completely differently on the SAME training run.

  FORMAT   a rule that applies to every input -- answer in JSON, always cite,
           refuse this category. Depends on the request TYPE, not its content, so
           one example teaches it for all inputs (eq:format-generalises).
  FACTS    a mapping from a specific key to a specific value. There is no rule to
           learn; each pair must be memorised, and memorising one says nothing
           about the next (eq:facts-do-not-generalise).

A tiny model is trained on inputs carrying both, and evaluated on keys it saw and
keys it did not.
"""
import numpy as np

rng = np.random.default_rng(131)

N_KEY, N_TYPE = 400, 6
N_FORMAT, N_VALUE = 4, 25
D_EMB, D_HID = 24, 64
EPOCHS, LR = 60, 0.08

# The two targets. FORMAT depends only on the request type; VALUE depends only
# on the key, and is an arbitrary lookup with no structure to generalise from.
format_of_type = rng.integers(0, N_FORMAT, size=N_TYPE)
value_of_key = rng.integers(0, N_VALUE, size=N_KEY)

# Keys the model will be trained on, and keys held out entirely.
perm = rng.permutation(N_KEY)
SEEN, UNSEEN = perm[:N_KEY // 2], perm[N_KEY // 2:]


def make_batch(keys, n):
    k = rng.choice(keys, size=n)
    t = rng.integers(0, N_TYPE, size=n)
    return k, t, format_of_type[t], value_of_key[k]


class Model:
    """Key embedding + type embedding -> hidden -> two heads. The only way to
    get VALUE right is to store it in the key embedding; FORMAT can be read off
    the type embedding alone."""

    def __init__(self):
        self.Ek = rng.normal(scale=0.3, size=(N_KEY, D_EMB))
        self.Et = rng.normal(scale=0.3, size=(N_TYPE, D_EMB))
        self.W1 = rng.normal(scale=np.sqrt(2 / (2 * D_EMB)), size=(2 * D_EMB, D_HID))
        self.b1 = np.zeros(D_HID)
        self.Wf = rng.normal(scale=np.sqrt(2 / D_HID), size=(D_HID, N_FORMAT))
        self.bf = np.zeros(N_FORMAT)
        self.Wv = rng.normal(scale=np.sqrt(2 / D_HID), size=(D_HID, N_VALUE))
        self.bv = np.zeros(N_VALUE)

    def forward(self, k, t):
        self.k, self.t = k, t
        self.x = np.hstack([self.Ek[k], self.Et[t]])
        self.h = np.maximum(self.x @ self.W1 + self.b1, 0)
        return self.h @ self.Wf + self.bf, self.h @ self.Wv + self.bv

    def step(self, gf, gv, lr):
        gWf, gbf = self.h.T @ gf, gf.sum(0)
        gWv, gbv = self.h.T @ gv, gv.sum(0)
        gh = (gf @ self.Wf.T + gv @ self.Wv.T) * (self.h > 0)
        gW1, gb1 = self.x.T @ gh, gh.sum(0)
        gx = gh @ self.W1.T
        np.add.at(self.Ek, self.k, -lr * gx[:, :D_EMB])
        np.add.at(self.Et, self.t, -lr * gx[:, D_EMB:])
        for p, g in ((self.W1, gW1), (self.b1, gb1), (self.Wf, gWf),
                     (self.bf, gbf), (self.Wv, gWv), (self.bv, gbv)):
            p -= lr * g


def ce(logits, y):
    z = logits - logits.max(1, keepdims=True)
    p = np.exp(z); p /= p.sum(1, keepdims=True)
    g = p.copy(); g[np.arange(len(y)), y] -= 1
    return g / len(y)


def evaluate(m, keys):
    k, t, yf, yv = make_batch(keys, 4000)
    lf, lv = m.forward(k, t)
    return float((lf.argmax(1) == yf).mean()), float((lv.argmax(1) == yv).mean())


print(f"{N_KEY // 2} keys seen in training, {N_KEY // 2} never seen.")
print(f"FORMAT is a function of the request type ({N_TYPE} types, "
      f"{N_FORMAT} formats).")
print(f"FACT is a function of the key ({N_KEY} keys, {N_VALUE} values, "
      f"chance = {1/N_VALUE:.3f}).\n")
print(f"{'examples per seen key':>23}{'':>3}{'FORMAT':>18}{'':>4}{'FACT':>18}")
print(f"{'':>23}{'':>3}{'seen':>9}{'unseen':>9}{'':>4}{'seen':>9}{'unseen':>9}")
print("-" * 76)

rows = {}
for per_key in (1, 4, 16, 64, 256):
    m = Model()
    n_batch = max(per_key * len(SEEN) // EPOCHS, 32)
    for _ in range(EPOCHS):
        for _ in range(max(n_batch // 128, 1)):
            k, t, yf, yv = make_batch(SEEN, 128)
            lf, lv = m.forward(k, t)
            m.step(ce(lf, yf), ce(lv, yv), LR)
    fs, vs = evaluate(m, SEEN)
    fu, vu = evaluate(m, UNSEEN)
    rows[per_key] = (fs, fu, vs, vu)
    print(f"{per_key:>23}{'':>3}{fs:>9.3f}{fu:>9.3f}{'':>4}{vs:>9.3f}{vu:>9.3f}")

lo, hi = rows[1], rows[256]
print(f"""
Read the two FORMAT columns first, and read them together. They are
approximately equal at every training budget -- {hi[0]:.3f} on keys the model
trained on and {hi[1]:.3f} on keys it has never seen. The format rule transferred
completely to inputs that were not in the training set, because there was a rule
to learn: format depends on the request type, and the types were all covered
(eq:format-generalises).

That is what makes format cheap. Once the model has seen each request type a few
times, it has the rule, and the rule applies to every future input regardless of
content. This is why instruction tuning works on a thousand examples
(cite:zhou2023lima) and why "always answer in this shape" is the thing
fine-tuning is genuinely good at.

Now the FACT columns, which behave in the opposite way. On seen keys, accuracy
climbs with repetition -- {lo[2]:.3f} at one example per key up to {hi[2]:.3f} at
256 -- which is memorisation working as memorisation does. On UNSEEN keys it sits
at {hi[3]:.3f} against a chance rate of {1/N_VALUE:.3f} and does not move at any
budget.

Not "worse". Not "needs more data". Flat at chance, permanently, because there is
nothing to generalise (eq:facts-do-not-generalise). The mapping from key to value
is arbitrary by construction -- as facts about your customers, your inventory or
your policies are arbitrary with respect to each other -- so learning four hundred
of them tells the model nothing whatsoever about the four hundred and first.

Those two behaviours from one training run are the whole argument for the
architecture of the previous two parts. If a capability is a RULE, fine-tuning
installs it cheaply and it generalises. If it is a FACT, fine-tuning memorises the
ones you showed it, generalises to none, and every new fact requires another
training run -- which is exactly the churn term that this chapter's first listing
shows decides the economics.

Retrieval has the complementary shape: it is poor at changing behaviour and
excellent at supplying a fact that was never in the weights, including one created
this morning. So the two are not competitors to be ranked. They address the two
halves of this table, and a system that needs both should use both -- fine-tune
the format, retrieve the facts.""")
```

## 9. Practical Example

**Cost per query says fine-tune.** A fine-tuned model carries no instructions, no
examples and no retrieved context. So each query costs **0.250, against 2.850 for
few-shot**. That is about eleven times cheaper. At high volume that is the whole
argument. And with stable requirements it holds: fine-tuning wins from the
hundreds of thousands of queries upward.

**Churn says otherwise, and by a lot.** With no requirement changes, the
break-even volume is **61,111** queries a year. With weekly changes it is
**1,944,667**. That is a factor of **32**. {{eq:breakeven-worked}} reproduces the
first number exactly. {{eq:churn-penalty}} explains why the line is so steep. Each
change costs a training run *plus rebuilding the evaluation*, and you divide that
by a saving of only a fraction of a token price per query.

In plain words: a team that changes its mind every week needs about two million
queries a year before fine-tuning pays off. Many real systems never get that busy.

> **IMPORTANT:** The rework cost is not the training job. That is the cheap
> half. It is rebuilding and rerunning the evaluation that proves the new weights
> did not break behaviour nobody was testing for. **A prompt change costs an edit
> and a test run. A weight change costs a release.** And a team with no such
> evaluation has a low rework cost *and* no idea whether its fine-tune broke
> anything. That is a worse position than the one this model prices.

**So the decision is usually argued on the measure where fine-tuning wins, and
settled on the measure where it often loses.** Before you start a training job,
count last year's requirement changes.

**And the question of what the model can learn settles most cases before cost
even comes up.** On one training run, **format carried over to unseen inputs at
1.000** at every budget. Meanwhile, **facts about unseen keys sat at 0.058,
against a chance rate of 0.040**. Those scores were scattered around chance, with
no trend, across a 256-fold increase in training data.

**At the same time, facts about *seen* keys climbed from 0.079 → 0.473.** That is
{{eq:memorise-not-generalise}}: training accuracy rising while held-out accuracy
stays flat. **That pattern means you are not under-trained and do not need more
data. You are asking the model to learn something with no structure to learn.**

There is an honest reading of the format column, and {{eq:coupon-coverage}}
supplies it. Format scored 1.000 not because the model generalised impressively,
but because **the set of cases was small and fully covered**. That is exactly the
point: format is cheap because you can list every case. **A "format" with
thousands of different cases is not a format. It is a table, and it will behave
like the second column.**

## 10. Production Considerations

**Write the evaluation before you choose a rung.** Without it you cannot tell what
any change bought you. You will pay the rework cost forever without knowing what
you got.

**Classify the requirement as a rule or a fact** ({{eq:target-decomposition}}).
It takes ten minutes and settles most cases.

**Count the requirement changes over the last year.** That number is
$n_{\text{ch}}$, and {{eq:churn-penalty}} makes it the biggest term in the cost.

**Try the prompt properly first.** Do a structured, measured pass, not a single
attempt.

**Do not fine-tune facts.** {{eq:fact-chance-floor}} has no term for data size.
More data will not help.

**If you do fine-tune, keep the training data and the evaluation under version
control together.** The next change will need both, and the evaluation is the
expensive one.

**Prefer constrained decoding for output schemas** ({{ch:llm-structured-output}}).
You get the same result with no training, and you can roll it back instantly.

**Budget for rollback.** A prompt can be reverted in seconds. Weights need a new
deployment. That difference belongs in the decision, not in the report you write
after something goes wrong.

## 11. Common Mistakes

**Comparing on cost per query alone.** That is the measure fine-tuning always
wins.

**Fine-tuning to install facts.** This is the most common and most expensive
mistake in this part.

**Deciding "we need more data" because held-out accuracy is flat.**
{{eq:memorise-not-generalise}} says the opposite.

**Fine-tuning before trying a real, structured prompting pass.**

**Having no evaluation, and then fine-tuning.** You have bought something you
cannot measure, plus a bill that keeps coming back.

**Treating retrieval and fine-tuning as rivals**, instead of as the two halves of
{{eq:target-decomposition}}.

**Forgetting that a fine-tune is a delta with side effects.** What it overwrites
is the subject of {{ch:ft-training-config}}, and it is rarely measured.

## 12. Failure Modes

**The fact fine-tune.** Symptom: excellent on the training set, chance level on
anything new, and every new fact needs another training run. Cause:
{{eq:facts-do-not-generalise}}.

**Churn bankruptcy.** Symptom: a fine-tuning effort that never catches up with
the requirement changes. Cause: {{eq:churn-penalty}}, never measured.

**Silent regression.** Symptom: the fine-tuned model is better at the target task
and worse at something nobody tested. See {{ch:ft-training-config}}.

**Evaluation-free adaptation.** Symptom: nobody can say whether the fine-tune
helped. This is the most common situation of all.

**Prompt abandonment.** Symptom: a fine-tune is deployed because prompting "didn't
work", when prompting was tried once, with no system.

**Format inflation.** Symptom: a "format" fine-tune that keeps needing to be
retrained, because the format has hundreds of special cases. It was a table all
along.

## 13. Alternatives

| Instead of fine-tuning | When it wins |
|---|---|
| better prompting ({{ch:llm-prompting}}) | almost always, first |
| constrained decoding ({{ch:llm-structured-output}}) | output schemas — same result, no training |
| retrieval ({{ch:rag-why}}) | anything that is a fact, or changes |
| a cascade ({{ch:llm-routing}}) | cost and latency, sooner than a fine-tune would |
| few-shot with a longer context | small volumes, fast iteration |
| LoRA rather than full fine-tuning ({{ch:ft-lora}}) | when you do fine-tune — cheaper, and forgets less |

**The last row is what the rest of this part is about.** It lowers the cost of the
top rung, but it does not change the shape of the decision. The second condition
in {{eq:fine-tuning-decision}} (is the requirement a rule?) does not care how
cheaply you can train.

## 14. Evaluation

**Measure the problem before you try to fix it**, and use the same measurement
afterwards.

**Measure held-out and training performance separately.** Watch for the gap
described by {{eq:memorise-not-generalise}}. It is the signal that tells you to
stop.

**Measure general ability, not only the target task.** The cost of a fine-tune
includes whatever it broke.

**Report the total cost of ownership**, not just the training cost
({{eq:adaptation-tco}}).

**Run the comparison again after each requirement change.** The break-even point
moves, and it moves against fine-tuning.

## 15. Advanced Concepts

**The ladder is really a smooth range, not four separate rungs.**
{{maturity:MATURE}} Prefix tuning ({{ch:ft-qlora-peft}}) learns a *continuous
prompt*: a prompt made of learned numbers rather than words. It sits between rung
one and rung four. That shows "in the context" and "in the weights" are two ends
of a scale, not two separate boxes.

**A fine-tune is a delta with algebraic structure.**
{{maturity:EMERGING}} The $\Delta$ in {{eq:adaptation-ladder}} can be added,
scaled and subtracted ({{ch:ft-merging}}). That makes "adapt the model" closer to
editing than to training.

**LoRA changes the cost, not the decision.** {{maturity:MATURE}}
{{cite:hu2021lora}} lowers $F_{\text{ft}}$ and $r_{\text{ft}}$, the up-front cost
and the cost per change. That moves $V^{*}$ down. But
{{cite:biderman2024loralearnsless}} shows LoRA also lowers what you get. **Both
sides move**, which is why {{ch:ft-lora}} is a full chapter and not a footnote.

**Synthetic data lowers one barrier and raises another.**
{{maturity:EMERGING}} {{cite:wang2023selfinstruct}} turns instruction data into
something you can generate with compute, instead of writing by hand. That removes
the usual reason not to fine-tune. But it brings in the diversity problem that
{{ch:ft-synthetic}} measures.

**The evaluation is the asset that lasts.** {{maturity:ESTABLISHED}} Models get
replaced, prompts get rewritten, adapters get retrained. **The evaluation set
outlives all of them.** It is the thing that makes any of these decisions
answerable. This is the same argument {{ch:mm-ocr}} made about the text layer,
applied here to the process.

**One assumption sits under every threshold in this chapter, and it is rarely
stated.** {{maturity:ESTABLISHED}} The decision model treats the base model as
fixed for as long as the adapter lives. It is not fixed. When the base model is
upgraded, the fine-tune stops being valid and the comparison must be run again.
That turns a one-off decision into a repeating cost, on a schedule set by someone
else's release dates. **The right number is not the cost of fine-tuning. It is
the cost of fine-tuning divided by how long you expect the base model to last.**
That shortens every payback period worked out above.

In plain words: if the provider releases a new base model every six months, your
fine-tune has a six-month shelf life, however good it is.

## 16. Connection to Previous Chapters

{{ch:fm-what-they-are}} gave you {{eq:adaptation-information-ratio}}, and
{{eq:facts-do-not-generalise}} makes it concrete. Adaptation carries little
information, and that little is best spent on a rule rather than a table.
{{ch:fm-instruction-tuning}} is the format half of this chapter's split, done at
scale. {{ch:rag-why}} made the same parametric/non-parametric decision from the
other side. That chapter asked where knowledge should live. This one asks whether
to move it. {{ch:llm-routing}}'s cost modelling is the method behind
{{eq:adaptation-tco}}. Looking ahead: {{ch:ft-sft}} does the format half properly,
{{ch:ft-lora}} changes $F_{\text{ft}}$, and {{ch:ft-training-config}} puts a price
on what the $\Delta$ in {{eq:adaptation-ladder}} destroys.

## 17. Exercises

1. Derive {{eq:breakeven-volume}} from {{eq:adaptation-tco}}. Check the 61,111
   in {{eq:breakeven-worked}} by hand.
2. In `adaptation-ladder-cost`, set `CHANGE_REWORK = 0.1`. This models a team
   with excellent automated evaluation. How far does the break-even move at 52
   changes?
3. Add a fifth mode: a LoRA fine-tune at one fifth of the training cost. At what
   rate of change does it beat prompting?
4. Prove {{eq:fact-chance-floor}}. State the assumption about $h$ that the proof
   depends on.
5. In `format-versus-facts`, make the value a *function* of the key's index (for
   example, $k \bmod 25$) instead of arbitrary. What happens to the unseen
   column? What does that tell you about the difference between rules and facts?
6. In the same listing, raise `N_TYPE` to 500. Does format still generalise? What
   does {{eq:coupon-coverage}} predict?
7. Using {{eq:fine-tuning-decision}}, classify five real requirements from a
   system you know. How many pass both conditions?
8. Estimate $r_{\text{ft}}$ for your own team. Time one full cycle of retraining
   and re-checking. Compare it with the 0.6 fraction used here.

## 18. Interview Questions

1. When should you fine-tune, and when should you not?
2. Why is cost per query the wrong measure to decide on?
3. What does fine-tuning teach reliably, and what does it not?
4. Your fine-tune has high training accuracy and flat held-out accuracy. What is
   the diagnosis? Does more data help?
5. Why did LIMA work with only a thousand examples?
6. A stakeholder wants the model to "know our product catalogue". What do you
   build?
7. What is the maintenance cost of a fine-tune, and what makes up most of it?
8. Does LoRA change the fine-tuning decision? Which parts of it?
9. What would you do before running any training job?
10. Why are retrieval and fine-tuning not rivals?

## 19. Research Questions

1. The rework fraction in {{eq:adaptation-tco}} is estimated, not measured. What
   does the real spread of $r_{\text{ft}}$ look like across teams, and what
   predicts it?
2. {{eq:target-decomposition}} splits requirements neatly into rules and facts.
   Real requirements are mixtures. Is there a cheap classifier that can estimate
   the mixture from a written specification?
3. {{eq:fact-chance-floor}} assumes an arbitrary mapping. Real facts have some
   structure (customers in the same segment behave alike). How much structure is
   needed before fine-tuning beats retrieval?
4. Prefix tuning sits between context and weights. Is there a principled way to
   decide where a given capability *should* live on that range?
5. The evaluation is the asset that lasts. Can evaluation sets be built to
   survive requirement changes? Or does churn make them out of date just as fast?

## 20. Chapter Summary

**Fine-tuning is the most over-prescribed fix in applied AI.** Published research
cannot correct this, because papers about fine-tuning fine-tune by design.

**The economics are usually argued on the wrong measure.** Cost per query
favours fine-tuning by about eleven to one, and that is real. But
{{eq:adaptation-tco}} has a second term, and {{eq:churn-penalty}} makes it the
biggest one. Measured: the break-even is **61,111** queries a year with stable
requirements, and **1,944,667** with weekly changes. That is a factor of **32**.
The rework is not the training job. It is rebuilding the evaluation that proves
nothing got worse. **A prompt change costs a test run. A weight change costs a
release.**

**And the question of what the model can learn settles most cases before cost
comes up.** From one training run: format carried over to unseen inputs at
**1.000**, and facts about unseen keys sat at **chance** (0.058 against 0.040),
with **no trend across a 256-fold increase in data**. {{eq:fact-chance-floor}}
has no data-size term because there is nothing to generalise.

**The pattern to recognise** is {{eq:memorise-not-generalise}}: training accuracy
climbing while held-out accuracy stays flat. It does not mean under-trained. It
does not mean you need more data. **It means the thing you are asking for has no
structure to learn.**

**And the reason format is cheap is less flattering than it looks.**
{{eq:coupon-coverage}} shows that the set of format cases was small and fully
covered, so there was nothing left to generalise to. That gives a useful warning:
**a format with thousands of special cases is a table**, and it will behave like
the fact column.

So here is the rule. The next eight chapters add conditions to it, and none of
them overturns it:

$$ \textbf{Fine-tune behaviour. Retrieve facts.} $$

It comes with the two conditions of {{eq:fine-tuning-decision}}: **volume times
stability past the break-even point, and a requirement that is a rule.** You need
both, not just one.

## 21. Further Reading

Read {{cite:zhou2023lima}} for the thousand-example result. Pay attention to its
interpretation rather than its number. The claim is that pretraining already
supplied the knowledge, and alignment just selects a format.
Read {{cite:ouyang2022}} for what instruction tuning at scale actually changed.
That is the format half of this chapter's split.
Read {{cite:lewis2020rag}} for the other half, and {{ch:rag-why}} for the same
decision approached from the knowledge side instead of the weights side.
Read {{cite:hu2021lora}} for what made the top rung cheaper. Read
{{cite:biderman2024loralearnsless}} straight after it, because it prices what
that discount costs. Together the pair is the honest version of "just use LoRA".
Read {{cite:wang2023selfinstruct}} for why the data barrier fell. {{ch:ft-synthetic}}
develops this, along with the problem it created.
