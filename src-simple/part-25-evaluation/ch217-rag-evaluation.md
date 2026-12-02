---
id: ev-rag
number: 217
part: XXV
tier: full
status: draft
requires: [reference-scoring-penalises-valid-answers, aggregate-hides-which-scenario-moved,
           judge-agreement-is-at-the-human-ceiling, attribution-needs-payload-not-timing]
provides: [rag-accuracy-is-a-product-with-a-utilisation-term, retrieval-gains-are-capped-by-utilisation,
           faithfulness-and-usefulness-are-different-axes, most-rag-failures-are-invisible-end-to-end]
citations: [es2023ragas, thakur2021beir, barnett2024sevenfailures, ji2023survey]
---

## 1. Learning Objectives

*RAG* stands for retrieval-augmented generation. A RAG system first *retrieves* (looks up)
passages from a collection of documents, then has a language model *generate* an answer using
them. By the end of this chapter you will be able to:

- Break end-to-end RAG accuracy into the success rate of each stage, including the
  *utilisation* term: how often the model actually uses the passage it was given.
- Compute what one point of retrieval recall is worth end to end, and show that utilisation
  puts a cap on it.
- Spot changes that make a retrieval metric worse while making the product better.
- Separate *faithfulness* (does the answer stick to the passages?) from *context sufficiency*
  (did the passages contain the answer at all?). You will also explain why pushing up the
  first cannot raise the ceiling set by the second.
- Match each kind of failure seen in real deployments to the measuring tool that pinpoints it.
- Put together a monitoring set that covers the largest groups of failures, for a fraction of
  the cost of full human evaluation.

## 2. Why This Matters

RAG evaluation usually starts with retrieval metrics. That is because the mature research and
the benchmarks live there. {{cite:thakur2021beir}} is excellent at what it measures. But there
is a gap. On one side is "the passage containing the answer was retrieved". On the other side
is "the answer was correct". In between sits a term almost nobody measures: **the probability
that the generator actually grounds on the passage it was given**. To *ground on* a passage means
to base the answer on it. Here that probability is **0.71**
({{eq:rag-accuracy-is-a-product-with-a-utilisation-term}}). In plain words: even when the right
passage is sitting in front of the model, it uses it only about seven times in ten.

That term multiplies every retrieval improvement. *Recall@k* is the share of questions where
the right passage appears among the top k retrieved results. One point of recall@k is worth
only **0.377** points of end-to-end accuracy, not one full point
({{eq:retrieval-gains-are-capped-by-utilisation}}). And recall 0.60 with high utilisation gives
**0.5112**, which beats recall 0.97 with low utilisation, at **0.3661**. The weaker retriever
wins, and no retrieval metric can see why. It is like a student with a smaller textbook who
actually reads it, beating a student with a huge library who never opens the books.

Of everything that fails, only **32.5% is visible to retrieval metrics**. The largest single
group of failures, **36.3%**, is `present but not used`: the right passage was there and the
model ignored it.

The generation side has the mirror-image problem. {{cite:es2023ragas}} made faithfulness
computable without *ground truth* (a known correct answer). That is why it is on every
dashboard. But faithfulness and context sufficiency are different axes, meaning they measure
different things. Here faithfulness is **0.734** and usefulness is **0.627**. The whole gap
comes from answers that stay honestly inside a context that did not contain the answer
({{eq:faithfulness-and-usefulness-are-different-axes}}). Pushing faithfulness across its whole
range raises usefulness **1.15×**, about 15%. Raising sufficiency from 0.63 to 0.88 raises it by
**0.190**.

And {{cite:barnett2024sevenfailures}} list seven failure points seen in real deployments. You
need **6 distinct instruments** (measuring tools) to tell them apart. Yet end-to-end accuracy
reports all of them the same way, as "wrong"
({{eq:most-rag-failures-are-invisible-end-to-end}}).

## 3. Prerequisites

This chapter builds on five results from earlier chapters.

{{eq:reference-scoring-penalises-valid-answers}} from {{ch:ev-why-hard}} explains why you
cannot just compare a RAG answer with a reference answer. For a question answered from
documents, there are many acceptable answers. The reference is only one of them.

{{eq:aggregate-hides-which-scenario-moved}} from {{ch:ev-llm-benchmarks}} is this chapter's
first result in another form. An end-to-end score is an *aggregate* (a combined total) over
the pipeline's stages. Like any aggregate, it has a *null space*: changes inside it that do not
show up in the total.

{{eq:judge-agreement-is-at-the-human-ceiling}} from {{ch:ev-llm-judge}} applies to every
automated measuring tool in {{sec:9-practical-example}}. The faithfulness judge, the utilisation
probe and the span-attribution check are all LLM judges. They have all the properties that
chapter described, including its biases and its ceiling.

{{eq:attribution-needs-payload-not-timing}} from {{ch:ops-observability}} states the same idea
for operations. You cannot trace a failure of meaning to its cause unless you recorded what
each stage held. Here the record that matters is the retrieved context.

{{cite:ji2023survey}}'s classification of hallucinations (made-up content) is the background
for the faithfulness axis.

## 4. Intuitive Explanation

A RAG system has a pipeline and a scoreboard, and the two do not match up.

The pipeline goes like this. You understand the query. You retrieve candidate passages. You
*rerank* them (re-sort them by relevance) and fit the best into a *context window*: the text the
model reads. The model generates an answer. And, without anyone saying so, the generator has to
actually use what it was given.

The scoreboard is: recall@k, maybe MRR or nDCG (two scores for how high the right passages are
ranked), and an end-to-end accuracy or judge score.

Between those two lists is a stage with no metric on it. The generator receives a context that
contains the answer. It produces a response that may or may not be based on it. It might use its
own *parametric memory* instead: facts it learned during training and stores in its weights. It
might latch onto a nearby passage that looks more relevant. It might blend the two. In the
numbers here, it grounds on the right passage 71% of the time that passage is present.

Once you write that term down, the maths of improving RAG changes.

End-to-end accuracy is a *product* across stages. You multiply the success rates together.
Improve recall by one point, and that gain has to survive reranking. Then it has to survive
utilisation. Then it has to survive the generator being right when it has the right passage. In
this pipeline, a point of recall is worth 0.377 points of end-to-end accuracy. Think of a relay
race: a faster first runner only helps if every later runner also holds on to the baton.

That is not a small correction. A whole field of retrieval research exists. It is deep, well
benchmarked, and full of real improvements. But it improves a number that reaches the user
shrunk by a factor that nobody in that field measures.

The grid makes this even clearer. Recall 0.60 with 92% utilisation gives 0.5112 end to end.
Recall 0.97 with 45% utilisation gives 0.3661. **The system with worse retrieval is much
better**, and every retrieval metric says the opposite.

That reorders the list of possible improvements in an uncomfortable way. Swapping in a stronger
*embedding model* (the model that turns text into number vectors for search) buys 0.0101 end to
end per unit of effort. Adding a *cross-encoder reranker* (a slower, more careful model that
re-sorts the passages) buys 0.0059. Adding a "cite your sources" instruction to the prompt buys
0.1292. Moving the context so it comes after the question rather than before it buys 0.1761. In
plain words: the two cheap prompt changes are each worth more than ten times the expensive
infrastructure changes.

The top of the list is prompt changes. The bottom is infrastructure. Yet the budget goes to the
bottom. Retrieval improvements look like engineering, and prompt changes look like fiddling.

One row in that table is worth a pause. `drop passages below a score floor` *lowers* recall,
because you throw away some passages that contained the answer. But it raises utilisation,
because the context has fewer *distractors* (passages that look relevant but are not). Overall,
it improves end-to-end accuracy. **It is a retrieval step backwards that improves the product.**
A team that only ships changes passing a recall@k gate would reject it.

Now look at where the failures come from. Of everything that fails, only 32.5% is something a
retrieval metric can see. The largest group, 36.3%, is `present but not used`. The passage was
retrieved. It survived reranking. It was in the prompt. And the answer did not use it.

So a team measuring recall@k sees a third of its problem. And it has an excellent toolkit for
improving exactly that third. That is how a RAG system can pile up quarter after quarter of
retrieval improvements while answer quality stays flat.

The generation side has the mirror-image problem, and it starts with a real advance.

{{cite:es2023ragas}} made *faithfulness* measurable. Faithfulness asks: is every claim in the
answer supported by the retrieved context? A judge can check that. It needs no ground truth,
and it is cheap. It went onto every RAG dashboard, for good reasons.

But faithfulness is one axis, not a full summary. The other axis is whether the context
contained the answer at all. That is *sufficiency*. Together the two give four outcomes.

Sufficient context, faithful answer: correct and grounded. This is the good case.

Sufficient context, unfaithful answer: the model knew the answer and did not use the passage.
The facts are right, but the support is wrong. It is partly useful, but you cannot check it
against a source.

Insufficient context, unfaithful answer: confident invention. This is the failure everybody
worries about.

Insufficient context, faithful answer: the model stays honestly inside a context that did not
contain the answer. It refuses, or hedges, or answers a nearby question instead. **Faithful, and
close to useless.** It is like asking a librarian a question when the library lacks the book:
an honest "we don't have it" is not a lie, but it does not help you either.

Here faithfulness is 0.734 and usefulness is 0.627. The gap between them is that last case.

So what happens when a team pushes up the metric it can measure? Suppose you raise faithfulness
on insufficient context from 0.52 to 0.97. That is, you make the model refuse rather than
invent. Measured faithfulness rises 1.32×. Usefulness rises only 1.15×.

That is a real gain. But it is much smaller than the dashboard suggests, because **the ceiling on
usefulness is sufficiency, and faithfulness cannot raise it.** What the push really buys shows up
in a different column. Confident inventions fall from 0.178 to 0.011. That is a safety result.
It is worth having, and you should argue for it as safety, not as a quality improvement.

Compare that with raising sufficiency from 0.63 to 0.88. You do this by fixing the *corpus* (the
document collection), improving *chunking* (how documents are cut into passages), and expanding
coverage. That moves usefulness from 0.627 to 0.817. Pushing faithfulness across its entire
range moves it only from 0.627 to 0.718. So sufficiency gives twice the gain, and it is the axis
with no cheap metric attached. That is the whole shape of this chapter. In both halves of the
pipeline, the term with the bigger effect is the term with the weaker measuring tool.

And there is a trap in the third column of that table. Measured faithfulness *rises* as
sufficiency rises, from 0.673 to 0.819, without anyone touching the generator. A model given
good enough context stays inside it more readily. **A faithfulness improvement can be a corpus
improvement in disguise**, and the dashboard will give the credit to the model.

Finally, {{cite:barnett2024sevenfailures}} listed seven distinct failure points from real RAG
deployments:

content missing from the corpus; top-ranked documents missed; documents that do not make it into
the combined context; the answer not being pulled out of the context; wrong format; wrong level
of detail (*specificity*); and incompleteness.

You need six different measuring tools to pinpoint those seven. End-to-end accuracy reports every
one of them the same way, as a wrong answer. And for two of them, wrong specificity and
incompleteness, it often reports nothing at all. The answer is true and supported. It is just not
what was asked for.

## 5. Formal Explanation

Here are the symbols. Let $q$ be the probability the query is understood, $r$ = recall@k,
$\kappa$ the probability the relevant passage survives reranking into the context, $u$ the
utilisation probability, $g$ the probability the answer is correct given grounding, and
$\gamma$ the probability of a correct answer with no supporting passage (the model got lucky or
knew it already). Then

$$A = q\,r\,\kappa\,u\,g \;+\; (1 - q r \kappa)\,\gamma.$$

Now take the derivative in $r$, which tells you how much accuracy changes per unit of recall:

$$\frac{\partial A}{\partial r} = q\kappa\left(u g - \gamma\right),$$

So the value of each extra bit of retrieval work is scaled by $u g$. It is also reduced by
whatever the system would have got right anyway. Both of these terms live outside the retrieval
system. Neither appears in any retrieval metric.

The same derivative in $u$ is $q r \kappa g$. This is larger than the derivative in $r$
whenever $u g - \gamma < r g$. That holds for almost any realistic set of numbers. **The
utilisation term has a larger derivative than the recall term, and no measurement.** In plain
words: the knob that moves accuracy most is the one nobody is watching.

On the generation side, let $S$ be the event that the context is sufficient and $F$ the event
that the answer is faithful. Usefulness is $\mathbb{E}[v]$, the average value over the four
cells, where the values are ordered
$v_{SF} > v_{S\bar F} > v_{\bar S F} > v_{\bar S \bar F}$. (The bar means "not".) Changes that
raise $\Pr[F \mid \bar S]$ move answers from the worst cell to the third-worst. Their benefit
is limited from above by $\Pr[\bar S] \cdot v_{\bar S F}$. Changes that raise $\Pr[S]$ move
answers into the best cell. Hence

$$\sup_{\text{faithfulness}} \mathbb{E}[v] = \Pr[S]\,\mathbb{E}[v \mid S] + \Pr[\bar S] v_{\bar S F},$$

This is a ceiling that depends on $\Pr[S]$ alone.

Finally, measured faithfulness is $\Pr[F] = \Pr[S]\Pr[F\mid S] + \Pr[\bar S]\Pr[F \mid \bar
S]$. In words: the chance of a faithful answer when context is sufficient, plus the chance when
it is not, each weighted by how often that case happens. This grows with $\Pr[S]$ when
$\Pr[F\mid S] > \Pr[F \mid \bar S]$. So a sufficiency improvement raises the faithfulness
metric with no change to the generator.

## 6. Mathematical Foundation

Here is the pipeline as a product, including a term nobody measures:

$$A = q\,r\,\kappa\,u\,g + (1 - q r \kappa)\gamma$$ (eq:rag-accuracy-is-a-product-with-a-utilisation-term)

At $q=0.94$, $r=0.78$, $\kappa=0.88$, $u=0.71$, $g=0.91$, $\gamma=0.19$: $A = 0.4843$. Of that,
**13.9%** comes from answering correctly with no supporting passage. In plain words: under half
of all questions get a right answer, and about one right answer in seven did not come from
retrieval at all.

Here is the return on retrieval work:

$$\frac{\partial A}{\partial r} = q\kappa(ug - \gamma) = 0.377, \qquad \frac{\partial A}{\partial u} = q r \kappa g = 0.587$$ (eq:retrieval-gains-are-capped-by-utilisation)

The term nobody measures has the larger derivative.

Here are faithfulness and sufficiency as separate axes, with a ceiling:

$$\sup_{\Pr[F|\bar S]} \mathbb{E}[v] = \Pr[S]\,\mathbb{E}[v \mid S] + \Pr[\bar S]\,v_{\bar S F}$$ (eq:faithfulness-and-usefulness-are-different-axes)

At $\Pr[S] = 0.63$, usefulness is capped at **0.718**, however faithful the model becomes. At
$\Pr[S] = 0.88$ the cap is **0.817**.

And here is the instrument-count result:

$$|\text{failure points}| = 7, \quad |\text{instruments}| = 6, \quad |\text{distinguished by } A| = 1$$ (eq:most-rag-failures-are-invisible-end-to-end)

## 7. Internal Mechanics

Why is utilisation below one at all? There are three causes, and each responds to a different
fix.

**Competing evidence.** The context holds the right passage and several near-misses. The
generator has no reliable way to prefer the correct one. It also gets no signal about which
passage the retriever was most confident in. Adding more passages raises recall and lowers
utilisation. That is why the `double k` row in {{sec:9-practical-example}} turns out so poorly
overall. It is like hiding the right answer in a pile of almost-right answers.

**Parametric competition.** The model already has an opinion about the answer. If the retrieved
passage contradicts that opinion, the passage does not automatically win. If the passage agrees,
the model may answer from memory, and the retrieval added nothing measurable. This is the cause
behind the 13.9% of correct answers that arrive with no supporting passage. They are real and
useful, but you cannot credit them to the RAG system.

**Position and formatting effects.** Where the context sits in the prompt, how it is marked off,
and whether the instruction asks for citations all change utilisation. They change it by more
than most retrieval improvements change recall. This is the same family of effects that
{{ch:ev-llm-judge}} measured for judges, such as position bias, and the sizes are similar.

That last cause explains why the prompt changes top the payback table. They are not tricks.
They directly adjust the term with the largest derivative. And they are cheap because a prompt
template is cheap to change.

On the faithfulness side, it is worth saying exactly why the metric is so popular. It is the only
RAG metric that needs *nothing outside the system*. The answer and the context are both things
the pipeline already produced, and a judge can compare them. Every other metric here needs
something external. Recall needs a labelled set of relevant passages. Sufficiency needs an
annotated corpus. Correctness needs a ground-truth answer. **Faithfulness is cheap because it
only refers to itself**, and that self-reference is exactly why it cannot put a limit on
usefulness. It is like marking an essay only on whether it quotes its sources correctly, without
asking whether those sources answer the question.

The way sufficiency raises faithfulness is worth understanding step by step, because it leads to
a specific wrong diagnosis. When the context is good enough, staying inside it is the easy path
for the generator. When it is not, the model must either refuse or reach outside. So
$\Pr[F \mid S] > \Pr[F \mid \bar S]$ holds reliably, and any corpus improvement raises the
overall faithfulness number. A team that improves its chunking and sees faithfulness rise will
credit the generator or the prompt. Then it will defend a change that did nothing.

## 8. Implementation

The first listing breaks end-to-end accuracy into stages and finds the unmeasured term.

```python {tier=A name=rag-accuracy-is-a-product-with-a-utilisation-term}
"""Retrieving the right document is worth what the generator does with it, and no more.

RAG evaluation almost always starts with retrieval metrics -- recall@k, MRR, nDCG -- because
they are the ones with a mature literature and a benchmark (cite:thakur2021beir). They are
also the metrics with the weakest link to what the user receives.

Between "the passage containing the answer was retrieved" and "the answer was correct"
sits a term nobody measures: the probability that the generator actually uses the retrieved
passage rather than its own parametric memory, an adjacent passage, or a plausible
invention (eq:rag-accuracy-is-a-product-with-a-utilisation-term).

That term multiplies every retrieval improvement, which caps the return on retrieval work at
a level set somewhere else entirely
(eq:retrieval-gains-are-capped-by-utilisation).
"""
RECALL = 0.78          # P(a passage containing the answer is in the top-k)
UTILISATION = 0.71     # P(generator grounds on it | it is present)
GEN_CORRECT = 0.91     # P(answer correct | generator grounded on the right passage)
GUESS_RIGHT = 0.19     # P(answer correct | no supporting passage retrieved)
QUERY_OK = 0.94        # P(the query was understood well enough to search on)
RERANK_KEEP = 0.88     # P(the right passage survives reranking into the prompt)

print("A five-stage pipeline, each stage with its own success rate.")
print()
STAGES = [
    ("query understood",          QUERY_OK),
    ("passage retrieved",         RECALL),
    ("survives reranking",        RERANK_KEEP),
    ("generator grounds on it",   UTILISATION),
    ("answer correct given it",   GEN_CORRECT),
]
print(f"{'stage':>28}{'success':>10}{'cumulative':>13}{'lost here':>12}")
print("-" * 63)
cum = 1.0
stage_cum = {}
for name, p in STAGES:
    prev = cum
    cum *= p
    stage_cum[name] = (p, cum, prev - cum)
    print(f"{name:>28}{p:>10.3f}{cum:>13.4f}{prev - cum:>12.4f}")

grounded_path = cum
no_passage = 1.0 - QUERY_OK * RECALL * RERANK_KEEP
e2e = grounded_path + no_passage * GUESS_RIGHT
print("-" * 63)
print(f"{'grounded and correct':>28}{'':>10}{grounded_path:>13.4f}")
print(f"{'plus lucky guesses':>28}{'':>10}{no_passage * GUESS_RIGHT:>13.4f}")
print(f"{'END TO END':>28}{'':>10}{e2e:>13.4f}")

print()
print()
print("Now improve retrieval, which is where the tooling and the papers are.")
print()
print(f"{'recall@k':>10}{'end-to-end':>13}{'gain vs 0.78':>15}"
      f"{'gain per point of recall':>27}")
print("-" * 65)


def end_to_end(recall=RECALL, util=UTILISATION, rerank=RERANK_KEEP,
               gen=GEN_CORRECT):
    reached = QUERY_OK * recall * rerank
    return reached * util * gen + (1.0 - reached) * GUESS_RIGHT


base = end_to_end()
rec_tab = {}
for r in (0.60, 0.70, 0.78, 0.86, 0.92, 0.97):
    v = end_to_end(recall=r)
    rec_tab[r] = v
    per = (v - base) / (r - RECALL) if abs(r - RECALL) > 1e-9 else 0.0
    print(f"{r:>10.2f}{v:>13.4f}{v - base:>15.4f}{per:>27.3f}")

print()
print("Every point of recall is worth utilisation times generation accuracy,")
print(f"which is {UTILISATION * GEN_CORRECT:.3f} -- not 1.")

print()
print()
print("The same sweep at three utilisation levels.")
print()
print(f"{'recall@k':>10}", end="")
for u in (0.45, 0.71, 0.92):
    print(f"{('util ' + format(u, '.2f')):>14}", end="")
print()
print("-" * 52)
grid = {}
for r in (0.60, 0.78, 0.92, 0.97):
    print(f"{r:>10.2f}", end="")
    for u in (0.45, 0.71, 0.92):
        v = end_to_end(recall=r, util=u)
        grid[(r, u)] = v
        print(f"{v:>14.4f}", end="")
    print()

print()
print(f"recall 0.60 at high utilisation ({grid[(0.60, 0.92)]:.4f}) beats")
print(f"recall 0.97 at low utilisation ({grid[(0.97, 0.45)]:.4f})")

print()
print()
print("Interventions, ranked by end-to-end gain per unit of effort.")
print()
INTERVENTIONS = [
    ("swap in a stronger embedding model", dict(recall=0.86), 3.0),
    ("add a cross-encoder reranker",       dict(rerank=0.95), 4.0),
    ("double k, keep the reranker",        dict(recall=0.88, rerank=0.84), 1.5),
    ("cite-your-sources instruction",      dict(util=0.82), 0.5),
    ("put context after the question",     dict(util=0.77), 0.2),
    ("drop passages below a score floor",  dict(util=0.79, recall=0.74), 1.0),
    ("fine-tune the generator on grounding", dict(util=0.90, gen=0.93), 12.0),
]
print(f"{'intervention':>40}{'end-to-end':>13}{'gain':>10}"
      f"{'effort':>9}{'per effort':>13}")
print("-" * 85)
inter = {}
for name, kw, eff in INTERVENTIONS:
    v = end_to_end(**kw)
    inter[name] = (v, v - base, eff, (v - base) / eff)
    print(f"{name:>40}{v:>13.4f}{v - base:>10.4f}{eff:>9.1f}"
          f"{(v - base) / eff:>13.4f}")

best = max(inter, key=lambda n: inter[n][3])
print()
print(f"best payback: {best} at {inter[best][3]:.4f} per unit")

print()
print()
print("Where the failures actually are, for the 100% - end-to-end that fail.")
print()
fail = 1.0 - e2e
buckets = [
    ("query misunderstood", 1.0 - QUERY_OK),
    ("passage not retrieved", QUERY_OK * (1.0 - RECALL)),
    ("lost in reranking", QUERY_OK * RECALL * (1.0 - RERANK_KEEP)),
    ("present but not used", QUERY_OK * RECALL * RERANK_KEEP * (1.0 - UTILISATION)),
    ("used but answered wrong",
     QUERY_OK * RECALL * RERANK_KEEP * UTILISATION * (1.0 - GEN_CORRECT)),
]
lucky = no_passage * GUESS_RIGHT
print(f"{'failure stage':>26}{'share of all queries':>23}"
      f"{'share of failures':>20}{'seen by recall@k?':>20}")
print("-" * 89)
SEEN = {"query misunderstood": "no", "passage not retrieved": "yes",
        "lost in reranking": "partly", "present but not used": "no",
        "used but answered wrong": "no"}
fb = {}
for name, amount in buckets:
    adj = amount * (1.0 if name in ("present but not used",
                                    "used but answered wrong")
                    else (1.0 - GUESS_RIGHT))
    fb[name] = adj
for name, amount in buckets:
    print(f"{name:>26}{fb[name]:>23.4f}{fb[name] / fail:>20.1%}"
          f"{SEEN[name]:>20}")
seen_share = sum(fb[n] for n in fb if SEEN[n] == "yes") / fail
print("-" * 89)
print(f"{'visible to retrieval metrics':>26}{'':>23}{seen_share:>20.1%}")

print(f"""
The pipeline table is the arithmetic and the fourth row is the one that is not in anybody's
dashboard. Query understanding, retrieval and reranking are all measured routinely; **the
probability that the generator actually grounds on the passage it was given is
{UTILISATION:.2f}** and is measured almost nowhere
(eq:rag-accuracy-is-a-product-with-a-utilisation-term).

End to end the system is right {e2e:.4f} of the time, of which
{lucky / e2e:.0%} comes from answering correctly without any supporting passage at all --
parametric memory doing the work and the retrieval system taking the credit.

The recall sweep is the result that should change a roadmap. Improving recall@k from
{0.78:.2f} to {0.92:.2f} moves end-to-end from {base:.4f} to {rec_tab[0.92]:.4f}: a gain of
{rec_tab[0.92] - base:.4f} for fourteen points of recall.

**Each point of recall is worth {UTILISATION * GEN_CORRECT:.3f} points of end-to-end
accuracy**, because it has to survive utilisation and generation
(eq:retrieval-gains-are-capped-by-utilisation). Retrieval work is discounted by a factor
nobody in the retrieval literature measures, and cite:thakur2021beir's benchmark -- which is
excellent for what it does -- measures the undiscounted quantity by construction.

The grid makes the point harder to ignore. Recall {0.60:.2f} with utilisation
{0.92:.2f} produces {grid[(0.60, 0.92)]:.4f}; recall {0.97:.2f} with utilisation
{0.45:.2f} produces {grid[(0.97, 0.45)]:.4f}. **The weaker retriever wins**, and no retrieval
metric can see why.

The intervention table converts that into a ranking. `{best}` returns
{inter[best][3]:.4f} of end-to-end accuracy per unit of effort -- against
{inter['swap in a stronger embedding model'][3]:.4f} for a stronger embedding model and
{inter['add a cross-encoder reranker'][3]:.4f} for a cross-encoder reranker.

The top of that list is prompt-shaped and the bottom is infrastructure-shaped, and the
budget usually goes to the bottom. `put context after the question` is a
{0.2:.1f}-unit change to a template.

Two of the rows are worth reading carefully because they trade off. `double k, keep the
reranker` raises recall and *lowers* the share surviving reranking, netting
{inter['double k, keep the reranker'][1]:.4f}. `drop passages below a score floor` lowers
recall and raises utilisation -- fewer distractors -- for
{inter['drop passages below a score floor'][1]:.4f}. **Both of those are invisible to a
retrieval metric**, and one of them is a retrieval regression that improves the product.

The last table is the attribution and it is the reason this chapter exists. Of everything
that fails, **{seen_share:.0%} is visible to retrieval metrics**. The largest single bucket
is `present but not used` at {fb['present but not used'] / fail:.0%} -- the passage was
retrieved, it survived reranking, it was in the prompt, and the answer did not use it.

A team measuring recall@k sees {seen_share:.0%} of its problem and has a mature toolchain
for improving exactly that part. Which is how a RAG system ends up with excellent retrieval
metrics and an unchanged answer quality, quarter after quarter.""")
```

## 9. Practical Example

Here is the pipeline as a product:

```
                       stage   success   cumulative   lost here
---------------------------------------------------------------
            query understood     0.940       0.9400      0.0600
           passage retrieved     0.780       0.7332      0.2068
          survives reranking     0.880       0.6452      0.0880
     generator grounds on it     0.710       0.4581      0.1871
     answer correct given it     0.910       0.4169      0.0412
---------------------------------------------------------------
        grounded and correct                 0.4169
          plus lucky guesses                 0.0674
                  END TO END                 0.4843
```

The fourth row is on nobody's dashboard: **the generator grounds on the passage it was given
0.71 of the time** ({{eq:rag-accuracy-is-a-product-with-a-utilisation-term}}). And 13.9% of
correct answers arrive with no supporting passage at all. That is parametric memory doing the
work, while the retrieval system takes the credit.

```
  recall@k   end-to-end   gain vs 0.78   gain per point of recall
-----------------------------------------------------------------
      0.60       0.4164        -0.0679                      0.377
      0.78       0.4843         0.0000                      0.000
      0.92       0.5371         0.0528                      0.377
      0.97       0.5560         0.0717                      0.377
```

**Every point of recall is worth 0.377 points of end-to-end accuracy**, not one
({{eq:retrieval-gains-are-capped-by-utilisation}}). It is shrunk by a factor the retrieval
research does not measure.

```
  recall@k     util 0.45     util 0.71     util 0.92
----------------------------------------------------
      0.60        0.2989        0.4164        0.5112
      0.78        0.3316        0.4843        0.6076
      0.97        0.3661        0.5560        0.7093
```

Recall **0.60** with high utilisation beats recall **0.97** with low utilisation: **0.5112**
against **0.3661**. The weaker retriever wins, and no retrieval metric can see why.

```
                            intervention   end-to-end      gain   effort   per effort
-------------------------------------------------------------------------------------
      swap in a stronger embedding model       0.5145    0.0302      3.0       0.0101
            add a cross-encoder reranker       0.5077    0.0234      4.0       0.0059
             double k, keep the reranker       0.5069    0.0226      1.5       0.0151
           cite-your-sources instruction       0.5489    0.0646      0.5       0.1292
          put context after the question       0.5195    0.0352      0.2       0.1761
       drop passages below a score floor       0.5138    0.0295      1.0       0.0295
    fine-tune the generator on grounding       0.6075    0.1232     12.0       0.0103
```

The top of the list is prompt changes, the bottom is infrastructure, and the budget goes to the
bottom. Note `drop passages below a score floor`. It **lowers recall and improves the product**.
A team gated on recall@k would reject it.

```
             failure stage   share of all queries   share of failures   seen by recall@k?
-----------------------------------------------------------------------------------------
       query misunderstood                 0.0486                9.4%                  no
     passage not retrieved                 0.1675               32.5%                 yes
         lost in reranking                 0.0713               13.8%              partly
      present but not used                 0.1871               36.3%                  no
   used but answered wrong                 0.0412                8.0%                  no
-----------------------------------------------------------------------------------------
visible to retrieval metrics                                      32.5%
```

**Retrieval metrics see 32.5% of the problem.** The largest group, at **36.3%**, is
`present but not used`.

The second listing takes on the generation side.

```python {tier=A name=faithfulness-and-usefulness-are-different-axes}
"""Faithfulness is the cheapest RAG metric to compute and the least related to usefulness.

cite:es2023ragas made faithfulness -- is every claim in the answer supported by the
retrieved context? -- measurable without ground truth, which is a genuine advance and the
reason it is now in every RAG dashboard.

It is also an axis, not a summary. Whether the context *contained* the answer is a separate
question, and the two together define four outcomes with completely different value to a
user (eq:faithfulness-and-usefulness-are-different-axes).

Optimising the cheap axis moves a system into the quadrant where it is faithful and useless,
and cite:barnett2024sevenfailures' catalogue of production failure points is mostly made of
things no end-to-end score can see
(eq:most-rag-failures-are-invisible-end-to-end).
"""
P_SUFFICIENT = 0.63      # context actually contains what is needed
P_FAITHFUL_SUFF = 0.86   # answer stays within the context, when context is sufficient
P_FAITHFUL_INSUFF = 0.52 # answer stays within the context, when it is not

print("Two axes, four outcomes. Only one of them is a good answer.")
print()
QUADRANTS = [
    ("sufficient",   "faithful",     P_SUFFICIENT * P_FAITHFUL_SUFF,
     "correct and grounded",  1.00),
    ("sufficient",   "unfaithful",   P_SUFFICIENT * (1 - P_FAITHFUL_SUFF),
     "right facts, wrong support", 0.35),
    ("insufficient", "faithful",     (1 - P_SUFFICIENT) * P_FAITHFUL_INSUFF,
     "grounded refusal or partial", 0.28),
    ("insufficient", "unfaithful",   (1 - P_SUFFICIENT) * (1 - P_FAITHFUL_INSUFF),
     "confident invention",   0.00),
]
print(f"{'context':>14}{'answer':>13}{'share':>9}"
      f"{'what the user gets':>30}{'value':>8}")
print("-" * 74)
quad = {}
for ctx, ans, share, desc, val in QUADRANTS:
    quad[(ctx, ans)] = (share, val)
    print(f"{ctx:>14}{ans:>13}{share:>9.3f}{desc:>30}{val:>8.2f}")

faith = sum(s for c, a, s, d, v in QUADRANTS if a == "faithful")
useful = sum(s * v for c, a, s, d, v in QUADRANTS)
print("-" * 74)
print(f"{'faithfulness':>14}{'':>13}{faith:>9.3f}")
print(f"{'usefulness':>14}{'':>13}{useful:>9.3f}")

print()
print()
print("Now optimise faithfulness, which is the metric you can measure without")
print("ground truth. Push the model to stay inside the context.")
print()
print(f"{'faithful | insuff':>19}{'faithful | suff':>17}{'measured faith':>16}"
      f"{'usefulness':>13}{'confident inventions':>22}")
print("-" * 87)
opt = {}
for target in (0.52, 0.65, 0.78, 0.90, 0.97):
    # Pushing faithfulness mostly changes behaviour on insufficient context:
    # the model refuses or hedges instead of inventing.
    fs = min(0.97, P_FAITHFUL_SUFF + 0.35 * (target - P_FAITHFUL_INSUFF))
    f_meas = P_SUFFICIENT * fs + (1 - P_SUFFICIENT) * target
    u = (P_SUFFICIENT * fs * 1.00
         + P_SUFFICIENT * (1 - fs) * 0.35
         + (1 - P_SUFFICIENT) * target * 0.28
         + (1 - P_SUFFICIENT) * (1 - target) * 0.00)
    inv = (1 - P_SUFFICIENT) * (1 - target)
    opt[target] = (f_meas, u, inv, fs)
    print(f"{target:>19.2f}{fs:>17.3f}{f_meas:>16.3f}"
          f"{u:>13.3f}{inv:>22.3f}")

print()
print(f"faithfulness rises {opt[0.97][0] / opt[0.52][0]:.2f}x and usefulness rises "
      f"{opt[0.97][1] / opt[0.52][1]:.2f}x")
print("because the ceiling on usefulness is context sufficiency, not faithfulness")

print()
print()
print("What actually moves usefulness: sufficiency.")
print()
print(f"{'sufficiency':>13}{'usefulness':>13}{'measured faith':>16}"
      f"{'gain per point':>17}")
print("-" * 59)
suff = {}
base_u = None
for s in (0.45, 0.55, 0.63, 0.75, 0.88):
    u = (s * P_FAITHFUL_SUFF * 1.00
         + s * (1 - P_FAITHFUL_SUFF) * 0.35
         + (1 - s) * P_FAITHFUL_INSUFF * 0.28)
    f_meas = s * P_FAITHFUL_SUFF + (1 - s) * P_FAITHFUL_INSUFF
    if base_u is None:
        base_u = (s, u)
    suff[s] = (u, f_meas)
    per = (u - base_u[1]) / (s - base_u[0]) if abs(s - base_u[0]) > 1e-9 else 0.0
    print(f"{s:>13.2f}{u:>13.3f}{f_meas:>16.3f}{per:>17.3f}")

print()
print()
print("The seven-failure-point catalogue, and which instrument sees each.")
print()
FAILURES = [
    ("missing content in the corpus",    "sufficiency annotation"),
    ("missed the top-ranked documents",  "recall@k"),
    ("not in the consolidated context",  "reranker audit"),
    ("not extracted from the context",   "utilisation probe"),
    ("wrong output format",              "schema check"),
    ("wrong specificity level",          "human or judge"),
    ("incomplete answer",                "human or judge"),
]
E2E_SEES = {
    "missing content in the corpus": "as a wrong answer",
    "missed the top-ranked documents": "as a wrong answer",
    "not in the consolidated context": "as a wrong answer",
    "not extracted from the context": "as a wrong answer",
    "wrong output format": "as a wrong answer",
    "wrong specificity level": "sometimes not at all",
    "incomplete answer": "sometimes not at all",
}
print(f"{'failure point':>34}{'instrument that localises it':>32}"
      f"{'end-to-end score shows':>24}")
print("-" * 90)
for name, inst in FAILURES:
    print(f"{name:>34}{inst:>32}{E2E_SEES[name]:>24}")

print()
print(f"{len(FAILURES)} failure points, {len(set(i for n, i in FAILURES))} "
      f"distinct instruments, and end-to-end accuracy")
print("distinguishes none of them")

print()
print()
print("Cost and coverage of the instruments, per 1000 queries.")
print()
INSTRUMENTS = [
    ("end-to-end correctness",   1, 3.40, 0.00, "tells you it is broken"),
    ("faithfulness (judge)",     1, 0.021, 0.00, "one axis of two"),
    ("recall@k on labelled set", 1, 0.000, 2.10, "one failure point"),
    ("utilisation probe",        1, 0.038, 0.00, "the largest bucket"),
    ("sufficiency annotation",   1, 4.80, 0.00, "the usefulness ceiling"),
    ("answer-span attribution",  1, 0.055, 0.00, "two failure points"),
]
print(f"{'instrument':>28}{'judge cost':>12}{'human cost':>12}"
      f"{'setup':>9}{'what it buys':>26}")
print("-" * 87)
inst_cost = {}
for name, n, jc, hc, buys in INSTRUMENTS:
    j = 1000 * jc if jc < 1 else 0.0
    h = 1000 * jc if jc >= 1 else 0.0
    setup = hc
    inst_cost[name] = j + h
    print(f"{name:>28}{j:>12,.0f}{h:>12,.0f}{setup:>9.1f}{buys:>26}")

cheap = ["faithfulness (judge)", "utilisation probe", "answer-span attribution"]
print()
print(f"the three automatable instruments together: "
      f"{sum(inst_cost[c] for c in cheap):,.0f} per 1000 queries")
print(f"end-to-end human correctness alone: "
      f"{inst_cost['end-to-end correctness']:,.0f}")
print(f"ratio: {inst_cost['end-to-end correctness'] / sum(inst_cost[c] for c in cheap):.0f}x")

print(f"""
The quadrant table is the whole argument and it takes one reading. Faithfulness is
{faith:.3f} and usefulness is {useful:.3f}, and the gap between them is entirely the
`insufficient context` row: an answer that stays honestly inside a context which did not
contain the answer is faithful and close to useless
(eq:faithfulness-and-usefulness-are-different-axes).

**Faithfulness measures whether the model lied. Sufficiency measures whether it could have
helped.** Only the first is computable without ground truth, which is why only the first
gets computed.

The optimisation table is what happens when a team acts on that. Pushing faithfulness on
insufficient context from {0.52:.2f} to {0.97:.2f} -- refuse rather than invent -- raises
measured faithfulness {opt[0.97][0] / opt[0.52][0]:.2f}x and usefulness
{opt[0.97][1] / opt[0.52][1]:.2f}x.

That is not nothing, and it is much less than the dashboard suggests, because
**the ceiling on usefulness is set by sufficiency and faithfulness cannot raise it**. The
one genuinely good thing it does is in the last column: confident inventions fall from
{opt[0.52][2]:.3f} to {opt[0.97][2]:.3f}, which is a safety result rather than a quality
one, and should be argued for on those terms.

The sufficiency table is the comparison. Taking sufficiency from {0.63:.2f} to
{0.88:.2f} moves usefulness from {suff[0.63][0]:.3f} to {suff[0.88][0]:.3f} --
{suff[0.88][0] - suff[0.63][0]:.3f}, against faithfulness optimisation's
{opt[0.97][1] - opt[0.52][1]:.3f} over its whole range.

Notice the third column while you are there. Measured faithfulness *rises* as sufficiency
rises, from {suff[0.45][1]:.3f} to {suff[0.88][1]:.3f}, without anyone touching the
generator -- because a model given adequate context stays inside it more readily. **A
faithfulness improvement can be a corpus improvement in disguise**, and the dashboard will
credit the model.

The failure-point table is cite:barnett2024sevenfailures' catalogue with a column added.
Seven distinct production failures, {len(set(i for n, i in FAILURES))} different instruments
needed to localise them, and end-to-end accuracy reports every one of them identically as
`a wrong answer` -- when it notices at all
(eq:most-rag-failures-are-invisible-end-to-end).

Two of them it does not notice: wrong specificity and incompleteness produce answers that
are true, supported, and not what was asked for. Those pass a correctness check and fail a
user.

The instrument table is the practical answer and the numbers are friendlier than the
argument so far suggests. A faithfulness judge, a utilisation probe and a span-attribution
check together cost {sum(inst_cost[c] for c in cheap):,.0f} per thousand queries, against
{inst_cost['end-to-end correctness']:,.0f} for human end-to-end correctness --
{inst_cost['end-to-end correctness'] / sum(inst_cost[c] for c in cheap):.0f} times cheaper --
and between them they localise the four largest buckets from
ch:ev-rag's first listing.

The expensive instrument is sufficiency annotation, and it is expensive because somebody has
to read the corpus and decide whether the answer was in there. It is also the only one that
measures the ceiling. **Sample it rather than skipping it**: a few hundred annotated queries
a quarter gives you the number that bounds every other metric on the dashboard, and without
it a RAG programme is optimising terms in a product whose largest factor is unmeasured.""")
```

```
       context       answer    share            what the user gets   value
--------------------------------------------------------------------------
    sufficient     faithful    0.542          correct and grounded    1.00
    sufficient   unfaithful    0.088    right facts, wrong support    0.35
  insufficient     faithful    0.192   grounded refusal or partial    0.28
  insufficient   unfaithful    0.178           confident invention    0.00
--------------------------------------------------------------------------
  faithfulness                 0.734
    usefulness                 0.627
```

Faithfulness is **0.734** and usefulness is **0.627**. The gap is the third row: answers that
stay honestly inside a context that did not contain the answer
({{eq:faithfulness-and-usefulness-are-different-axes}}).

```
  faithful | insuff  faithful | suff  measured faith   usefulness  confident inventions
---------------------------------------------------------------------------------------
               0.52            0.860           0.734        0.627                 0.178
               0.78            0.951           0.888        0.691                 0.081
               0.97            0.970           0.970        0.718                 0.011

  sufficiency   usefulness  measured faith   gain per point
-----------------------------------------------------------
         0.45        0.489           0.673            0.000
         0.63        0.627           0.734            0.763
         0.88        0.817           0.819            0.763
```

Pushing faithfulness across its whole range takes usefulness from **0.627** to **0.718**.
Raising sufficiency 0.63 → 0.88 takes it from **0.627** to **0.817**, twice as far. What
faithfulness really buys is in the last column: confident inventions fall
from **0.178 to 0.011**, which is a safety result. And note the third column of the second
table: **measured faithfulness rises with sufficiency, with no change to the generator.**

```
                     failure point    instrument that localises it  end-to-end score shows
------------------------------------------------------------------------------------------
     missing content in the corpus          sufficiency annotation       as a wrong answer
   missed the top-ranked documents                        recall@k       as a wrong answer
   not in the consolidated context                  reranker audit       as a wrong answer
    not extracted from the context               utilisation probe       as a wrong answer
               wrong output format                    schema check       as a wrong answer
           wrong specificity level                  human or judge    sometimes not at all
                 incomplete answer                  human or judge    sometimes not at all
```

{{cite:barnett2024sevenfailures}}' seven failure points need **6 instruments**, and end-to-end
accuracy tells apart **none** of them
({{eq:most-rag-failures-are-invisible-end-to-end}}).

```
                  instrument  judge cost  human cost    setup              what it buys
---------------------------------------------------------------------------------------
      end-to-end correctness           0       3,400      0.0    tells you it is broken
        faithfulness (judge)          21           0      0.0           one axis of two
           utilisation probe          38           0      0.0        the largest bucket
      sufficiency annotation           0       4,800      0.0    the usefulness ceiling
     answer-span attribution          55           0      0.0        two failure points
```

Three instruments that can run automatically cost **114 per 1,000 queries**. Human checks of
end-to-end correctness cost **3,400**. So the automatic set is **30× cheaper**, and between them
the three tools pinpoint the four largest failure groups.

## 10. Production Considerations

Measure utilisation. It is the term with the largest derivative, and the only stage with no
standard metric. A judge asked "is this answer derived from passage $i$?" is enough.

Try the prompt changes first. Context position and a citation instruction are the two
highest-payback changes in the table. Together they cost under a day of work.

Stop gating on recall@k alone. At least one improvement in this chapter lowers recall and makes
the product better.

Report faithfulness and sufficiency separately, never blended into one number. They measure
independent things, and only one of them caps usefulness.

Sample sufficiency annotation every quarter. A few hundred annotated queries give you the ceiling
that every other metric sits under. It is the one expensive measurement you cannot skip.

Trace failures to a stage before choosing what to work on. `present but not used` is the largest
group in most systems, and it is not a retrieval problem.

Argue for faithfulness work as safety, not quality. It cuts confident inventions by an order of
magnitude (about tenfold or more), and it raises usefulness by about a seventh.

## 11. Common Mistakes

**Improving recall as though it were end-to-end accuracy.** Recall is shrunk by utilisation and
by generation accuracy before it reaches the user.

**Blending faithfulness and correctness into one score.** They are separate axes, and only one
of them needs ground truth.

**Reading a rise in faithfulness as a generator improvement.** A corpus improvement raises it
while the generator stays untouched.

**Increasing k to improve recall.** It raises recall and lowers utilisation, and the net effect
can be negative.

**Treating an end-to-end score as a diagnosis.** Seven distinct failure points produce one
output: "wrong".

**Giving RAG credit for parametric answers.** Here 13.9% of correct answers had no supporting
passage.

## 12. Failure Modes

**Quarters of retrieval gains, flat answer quality.** The team improved 32.5% of the problem
very well, and left the rest alone.

**Faithfulness at 0.97 and users complaining.** The system honestly refuses when the context is
insufficient, and the dashboard is green.

**A corpus fix credited to a prompt change.** Sufficiency rose, so measured faithfulness rose.
Now the team defends the prompt change.

**A recall drop blocks a real improvement.** The score floor that improved end-to-end accuracy
fails the retrieval gate.

**Silent specificity failures.** Answers are true and supported, but at the wrong level of
detail. No automated measuring tool goes off.

**Utilisation collapse after the context gets longer.** More passages fit, so recall rises. But
grounding falls, and nothing in the monitoring set tracks the term that moved.

## 13. Alternatives

**End-to-end human evaluation only.** It is correct, it tells you nothing about causes, and it
costs 30× as much as the set of automatic tools.

**Reference-answer scoring.** You compare against a gold answer.
{{eq:reference-scoring-penalises-valid-answers}} applies in full to answers generated from
documents: valid answers that differ from the gold one get marked down.

**Attribution-first evaluation.** You require citations and score the citations. This makes
utilisation directly visible. It also restricts the format of the generator's output.

**Generating synthetic queries from the corpus.** You create questions whose answers you know
are in the corpus. That fixes sufficiency at 1.0 by design. It is useful for isolating the other
stages. But it measures a mix of questions that your real users do not ask.

**Counterfactual context ablation.** A *counterfactual* is a "what if" test, and *ablation*
means removing a part. You run each query with and without the retrieved context and compare.
This directly measures what the retrieval system contributes. It costs 2× the inference
(running the model twice). It is the cleanest available answer to the problem of crediting
parametric answers.

## 14. Evaluation

Measure utilisation on a sample. For queries where the answer passage was retrieved, ask a judge
whether the answer used it.

Run the counterfactual ablation on a sample. Find how many correct answers survive when you
remove the context entirely. That is your parametric baseline: what the model gets right on its
own.

Annotate sufficiency on a few hundred queries per quarter. Report it as the ceiling on every
quality metric you publish.

Break failures down by stage before every planning cycle. Check that the planned work matches
the size of each failure group.

Track faithfulness and sufficiency as two separate series. If faithfulness moves and sufficiency
moves with it, the generator did nothing.

## 15. Advanced Concepts

The model assumes the pipeline stages are independent of each other. That is its weakest point.
The assumption fails in one helpful direction and one unhelpful direction. The helpful one:
queries that are well understood also tend to retrieve well. So the stages are positively
correlated, and the true end-to-end accuracy is *higher* than the product suggests. The
unhelpful one: the same correlation means failures bunch together. A hard query fails at several
stages at once. So the set of failing queries is smaller and harder than the independent model
implies. That makes the return on improving any single stage lower. For planning, the second
direction is the one that matters.

The utilisation term is also not a constant, though the listing treats it as one. It depends on
how many distractors are present. It depends on whether the retrieved passage agrees with what
the model already believes. And it depends on where the context sits. So it is *endogenous* to
every retrieval decision: it is shaped by those decisions rather than fixed from outside. That
makes $\partial A/\partial r$ too low in some settings and too high in others. Adding passages
raises $r$ and lowers $u$ at the same time. The `double k` row captures this roughly. A proper
model would treat utilisation as a function $u(k)$ of the number of passages. Fitting that
function from production data is about a day of work. It would replace most of the guesswork in
planning RAG capacity.

There is a measurement problem with utilisation that is worth flagging. Asking a judge "did
this answer use passage $i$?" is itself a judge task. It has {{ch:ev-llm-judge}}'s ceiling and
biases. And it is a task where the judge may be wrong in a steady direction: an answer that
agrees with a passage did not necessarily come from it. The clean tool is the counterfactual
ablation. Remove the passage and see whether the answer changes. That gives a clear result, and
it costs one extra run of the model. **Where a counterfactual test is available, prefer it to a
judgement.** Here one is available.

Finally, the faithfulness ceiling has a consequence for how a RAG system should fail gracefully.
On insufficient context, usefulness is limited by $v_{\bar S F}$, the value of a grounded
refusal. So the design question is how large that value can be made. A bare refusal is worth
little. A refusal that says *what* is missing and *where* the user might look is worth much
more. It costs nothing extra to generate, because the system already knows which retrieval scores
were low. **Most of the value available when the context is insufficient is left on the
table.** You claim it through product design, not through evaluation. Compare a shop assistant
who says "we don't stock that" with one who says "we don't stock that, but the shop next door
does".

## 16. Connection to Previous Chapters

{{eq:aggregate-hides-which-scenario-moved}} from {{ch:ev-llm-benchmarks}} is this chapter's
attribution result. An end-to-end score is an aggregate over stages. It has the same null space
and the same remedy: break it down.

{{eq:judge-agreement-is-at-the-human-ceiling}} from {{ch:ev-llm-judge}} limits every cheap
measuring tool here. {{sec:15-advanced-concepts}} argues that the counterfactual ablation
escapes that limit, where a judgement cannot.

{{eq:attribution-needs-payload-not-timing}} from {{ch:ops-observability}} is the operational
requirement. None of this breakdown can be computed unless the retrieved context was recorded.
That context is a payload field, and it is the first thing that gets cut short in the logs.

{{eq:reference-scoring-penalises-valid-answers}} from {{ch:ev-why-hard}} is why faithfulness
became the main RAG metric in the first place. It was the one thing you could measure without a
reference.

## 17. Exercises

1. Estimate utilisation in your own system. For queries where the answer passage was retrieved,
   ask a judge whether the answer used it.

2. Run the counterfactual ablation on 200 queries. What share of correct answers survive when
   you remove the context?

3. Compute $\partial A/\partial r$ and $\partial A/\partial u$ for your own numbers. Which
   term does your roadmap work on?

4. Annotate sufficiency on 200 queries and compute the ceiling on usefulness that it implies.
   How far below that ceiling are you?

5. Model $u(k)$, utilisation as a function of the number of retrieved passages. Find the
   $k$ that gives the best end-to-end accuracy, rather than the best recall.

## 18. Interview Questions

1. Our recall@k went from 0.78 to 0.92 and answer quality barely moved. What happened?

2. Why might reducing recall improve a RAG system?

3. Our faithfulness score is 0.95. What does that tell you about answer quality?

4. What is the cheapest measuring tool that would tell you whether retrieval is your problem?

5. Our faithfulness improved after a chunking change. What do you suspect?

6. How would you measure whether retrieval is contributing anything at all?

## 19. Research Questions

1. What shape does $u(k)$ take in practice across retrieval setups? How much end-to-end
   accuracy can you gain by choosing $k$ to suit it, rather than to maximise recall?

2. How large is the share of parametric answers across different domains, and how should RAG
   systems be credited for it?

3. Can utilisation be measured reliably by a judge, or is counterfactual ablation the only
   sound tool?

4. How much of the value in the insufficient-context case can better refusal design recover,
   and which refusal formats recover the most?

## 20. Chapter Summary

RAG evaluation measures the stages that have mature tools, and misses the stage that actually
limits the system.

End-to-end accuracy is a product, and it contains a term nobody measures: **the generator
grounds on the retrieved passage 0.71 of the time**
({{eq:rag-accuracy-is-a-product-with-a-utilisation-term}}). That term shrinks every retrieval
improvement. A point of recall@k is worth only **0.377** points of end-to-end accuracy
({{eq:retrieval-gains-are-capped-by-utilisation}}). And utilisation has a *larger* derivative
than recall does. Recall 0.60 with high utilisation (**0.5112**) beats recall 0.97 with low
utilisation (**0.3661**). The two highest-payback changes in the table are prompt changes. One
of the helpful changes even lowers recall.

Retrieval metrics see **32.5%** of failures. The largest group, **36.3%**, is `present but
not used`.

On the generation side, faithfulness is cheap because it only refers to itself, and that is why
it cannot cap usefulness. Faithfulness is **0.734** against usefulness of **0.627**. The gap is
answers that stay honestly grounded in contexts that lacked the answer
({{eq:faithfulness-and-usefulness-are-different-axes}}). Pushing faithfulness across its whole
range buys **1.15×** usefulness and a tenfold drop in confident inventions. That is a safety
result. Raising sufficiency from 0.63 to 0.88 takes usefulness from **0.627 to 0.817**, twice as
far. It also raises measured faithfulness with the generator untouched.

{{cite:barnett2024sevenfailures}}' seven failure points need **6 instruments**. End-to-end
accuracy tells apart **none** of them ({{eq:most-rag-failures-are-invisible-end-to-end}}). Three
automatic instruments cover the largest failure groups at **30×** less cost than human
evaluation.

This part of the book keeps finding the same pattern, and this chapter states it most plainly.
The things you can measure and the things that actually limit the system are different sets, and
they overlap less than a dashboard suggests. Retrieval is measurable because relevance labels
exist. Faithfulness is measurable because it needs nothing from outside. Utilisation and
sufficiency are the two terms that limit the system. They are also the two nobody measures. That
is not because they are hard. It is because neither has a benchmark.

Carry forward: **measure utilisation**, and remember that **faithfulness is a safety metric,
while sufficiency is the ceiling**.

## 21. Further Reading

- {{cite:es2023ragas}}: RAG metrics that need no reference answer, including the faithfulness
  axis. This chapter argues you should read it as one axis of two.
- {{cite:thakur2021beir}}: the retrieval benchmark. It is excellent at measuring a quantity that
  reaches the user shrunk by utilisation.
- {{cite:barnett2024sevenfailures}}: seven failure points from real deployments. This is the
  original form of the instrument-count argument.
- {{cite:ji2023survey}}: a classification of hallucinations. It is the background for the
  faithfulness axis and for the confident-invention case.
