---
id: rag-corrective
number: 114
part: XII
tier: full
status: draft
requires: [rag-why, rag-generation, rag-query-understanding, rag-graph,
           llm-hallucination, llm-routing, llm-long-context]
provides: [retrieval-grading, corrective-retrieval, terminal-versus-recoverable-handlers,
           retrieval-abstention, adaptive-retrieval-routing, distraction-penalty,
           router-breakeven-accuracy]
citations: [yan2024crag, asai2023selfrag, jeong2024adaptiverag, jiang2023flare,
            es2023ragas, gao2023ragsurvey, liu2023lost]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why the standard RAG pipeline has **no error condition**: no point at
  which it notices that something went wrong. You will also say what that costs in
  confident wrong answers.
- Write the value of a retrieval grader as a decision problem. A *grader* is a
  check that scores whether the retrieved text is any good. In your analysis, the
  grader's own error rate is a main term, not an afterthought.
- Explain, and show with a measurement, why a **recoverable** handler (retry) gets
  worse under grader noise at less than half the rate of a **terminal** one
  (abstention). A *handler* is what the system does when the grade fails. You will
  see why this decides which of the two goes first.
- Compute the accuracy a query router must beat before it does better than the
  better of two fixed policies. A *router* decides, query by query, whether to
  retrieve at all.
- Show that how hard routing is and how much it is worth move in opposite
  directions. So the mix of queries you get, not the classifier, is the thing to
  measure first.

## 2. Why This Matters

Every chapter so far has tried to make retrieval better. This one starts from a
plain fact: retrieval will still fail sometimes. Then it asks the question the
pipeline never asks: **what happens then?**

In the design everyone ships, the answer is: nothing. Retrieval returns $k$
chunks whether or not any of them is relevant. The generator then writes an answer
from whatever arrived. That answer is fluent, cited and wrong.
{{ch:rag-generation}}'s citations make it *more* convincing, not less. There is
no branch, no threshold and no error path. **In a standard RAG system, a failed
retrieval is not an error condition. It is just another input.**

{{sec:9-practical-example}} puts a number on that. Suppose retrieval fails 30% of
the time, which is quite normal in production. Then **38% of everything the
system says is a confident, cited, wrong answer.** That is nearly two answers in
every five.

{{cite:yan2024crag}} and {{cite:asai2023selfrag}} put a judgement step between
retrieval and generation. {{cite:jeong2024adaptiverag}} moves the judgement even
earlier: should retrieval happen at all? Both make the same move: **they take a
policy that was hidden and make it explicit.** And both are the escalation
decision from {{ch:llm-routing}} in a new setting. That is why this chapter can
reuse that chapter's tools instead of building them again.

{{maturity:MATURE}} Retrieval grading with a retry path is standard and cheap.
{{maturity:EMERGING}} Learned reflection tokens and query-complexity routers work
well. But people rarely run the break-even analysis in
{{sec:9-practical-example}} before adopting them.

## 3. Prerequisites

You will draw on several earlier chapters:

- {{ch:llm-hallucination}}, for {{eq:risk-coverage}} and {{eq:abstention}}. This
  chapter is that material again, with retrieval quality as the confidence
  signal.
- {{ch:llm-routing}}, for {{eq:cascade-cost}} and {{eq:escalation-threshold}}.
- {{ch:rag-generation}}, for why an answer with no real grounding still arrives
  with citations attached.
- {{ch:rag-query-understanding}}, for the query rewrite that a corrective loop
  performs.
- {{ch:llm-long-context}}, for {{eq:u-shape}}, and for why irrelevant context is
  not free.

## 4. Intuitive Explanation

### The missing branch

Draw the standard pipeline and look for the "if" statement:

```text
   query -> retrieve k chunks -> stuff into prompt -> generate -> answer
                     |
                     +-- no branch here. none. ever.
```

Every other part of a production system has a failure path. A database call has
a timeout. A payment can be declined. A parser can raise an exception. Retrieval
has a **top-$k$ list that is never empty**. Similarity search always returns its
$k$ nearest neighbours, however far away they are.

That is the whole problem in one sentence. **Retrieval cannot fail loudly. It can
only return the least-bad rubbish it has.** The system has no way to tell "here
are the three paragraphs that answer this" from "here are the three least
irrelevant paragraphs in a corpus that does not contain the answer". Both are just
lists of three chunks.

It is like a search engine that always shows exactly ten results, even when none
of them is what you asked for, and never says "no results found".

### Adding the branch

A **grader** scores the retrieved set against the query and makes a decision.
When the grade fails, you have three possible handlers. They are not the same:

1. **Abstain**: say "I don't know". This is cheap and safe. But it also refuses
   some questions it would have answered correctly.
2. **Retry**: rewrite the query ({{ch:rag-query-understanding}}), or search a
   different source such as the web, and try again.
3. **Degrade**: answer from parametric knowledge (what the model learned in
   training, stored in its weights), and flag the answer as having no source.

Most write-ups present these as alternatives. **They are not alternatives. They
are an order.** {{sec:9-practical-example}} shows the order matters more than the
choice: retry first, then abstain if the retry also fails.

### Why the ordering matters — the load-bearing idea

Here is the mental model to keep. It is worth more than the specific
techniques.

The grader is a classifier, and classifiers are sometimes wrong. What does a
grader's mistake cost? **That depends entirely on what the handler does with
it.**

> **A terminal handler makes the decider's mistakes permanent. A recoverable
> handler absorbs them.**

Take abstention. A false "bad" grade on a perfectly good retrieval costs the
**entire answer**: you refused a question you could have answered. Now take
retry. The same mistake costs **one extra retrieval call**. Then the grader gets a
second look, and it can still choose the original attempt after all.

Think of a shop assistant who is unsure whether a banknote is fake. If the rule is
"refuse the sale", every mistake loses a customer. If the rule is "check it under
a second light", a mistake costs a few seconds.

Same grader, same error rate, very different damage. {{sec:9-practical-example}}
measures it. As the grader goes from perfect to badly noisy, abstention loses
0.102 of accuracy and retry loses 0.047. That is **less than half.**

So "put the cheap recoverable handler first" is not a matter of taste. It follows
directly from where the system's unreliability sits.

### Should retrieval happen at all?

The second half of the chapter moves the decision earlier. **Always-retrieve is a
policy, not a default**, and it has a cost you cannot see until you measure it.
Suppose the model could already answer a query on its own. Retrieving for it then
*lowers* accuracy. The irrelevant text takes up room in the context
({{ch:llm-long-context}}). It carries the authority of having been retrieved. And
it invites the model to base its answer on it.

So there are two fixed policies: always retrieve and never retrieve. Which one
wins depends on the query mix, meaning what share of your queries need the corpus.
A router chooses query by query. {{sec:9-practical-example}} finds that **how hard
routing is and how much it is worth move in opposite directions.** That changes
what you should build.

## 5. Formal Explanation

### 5.1 The default pipeline, written out

Let $R(q)$ be the retrieved set, and let $r \in [0,1]$ be how relevant it is to
$q$ (0 means useless, 1 means perfect). The standard system computes

$$ a = G\big(q, R(q)\big) \qquad \text{for every } q, \text{ unconditionally} $$ (eq:no-handler)

In plain words: it always generates from whatever came back, with no check.

Model the generator as getting the answer right more often when $r$ is higher.
For a concrete case, take $\Prob[\text{correct} \mid r] = r$: the chance of a
correct answer equals the relevance. Then the outcomes split like this:

$$ \Prob[\text{correct}] = \mathbb{E}[r], \qquad \Prob[\text{confident wrong}] = 1 - \mathbb{E}[r] $$ (eq:harm-rate)

**Every wrong answer is harm**, not a harmless blank. It is fluent, it is cited,
and nothing later in the pipeline marks it as ungrounded. At
$\mathbb{E}[r] = 0.62$ (average relevance 0.62), the system is wrong, with
citations, 38% of the time.

### 5.2 The grading decision

Now add a grader. It sees the relevance through some noise: it reports
$\hat{r} = r + \varepsilon$, where $\varepsilon \sim
\mathcal{N}(0, \sigma^2)$. In plain words, its reading is the true relevance plus
a random error, and sigma says how big that error typically is. Pick a threshold
$\tau$. The policy branches on whether $\hat{r} \ge \tau$. Compared with having no
handler, its value is

$$ V = \underbrace{\Prob[\hat{r} < \tau,\; r \text{ low}] \cdot \big(v_{\text{handler}} - v_{\text{gen}}\big)}_{\text{true positives: the gain}} \;-\; \underbrace{\Prob[\hat{r} < \tau,\; r \text{ high}] \cdot \big(v_{\text{gen}} - v_{\text{handler}}\big)}_{\text{false positives: the cost}} $$ (eq:grading-value)

In plain words: the gain is the bad retrievals the grader correctly catches,
times how much the handler helps on them. The cost is the good retrievals the
grader wrongly flags, times how much the handler hurts on them.

Two things follow straight away. Both are usually skipped.

**First, $\sigma$ is a setting of the system, not a fact about the world.** The
grader is usually an LLM call with a rubric (a written scoring guide). Its error
rate can be measured and improved. Papers evaluate at $\sigma \approx 0$, a
perfect grader, and report only the gain term.

**Second, the cost term is scaled by $v_{\text{gen}} - v_{\text{handler}}$: what a
false positive costs you. And that amount is set by which handler you chose.**
That gives the chapter's central definition.

### 5.3 Terminal and recoverable handlers

$$ \text{terminal: } v_{\text{handler}} = v_{\text{abstain}} = 0 \quad\Longrightarrow\quad \text{false-positive cost} = v_{\text{gen}} $$ (eq:terminal-handler)

$$ \text{recoverable: } v_{\text{handler}} = \mathbb{E}\big[\max(r, r')\big] \ge v_{\text{gen}} \quad\Longrightarrow\quad \text{false-positive cost} \approx c_{\text{retrieval}} $$ (eq:recoverable-handler)

In plain words: with abstention, a false alarm costs you the whole value of the
answer. With retry, a false alarm costs you about one extra retrieval call.

Under a recoverable handler, the false-positive cost is **a retrieval call**, not
an answer. A second attempt cannot be worse than the first, as long as the grader
keeps the better of the two. So

$$ \frac{\partial V_{\text{terminal}}}{\partial \sigma} \;\ll\; \frac{\partial V_{\text{recoverable}}}{\partial \sigma} \;\;(\text{both negative}) $$ (eq:noise-sensitivity)

In plain words: as the grader gets noisier, the terminal system loses value much
faster than the recoverable one.

**{{eq:noise-sensitivity}} is the chapter's main structural result.** It says
something wider than RAG. When a decision-maker is unreliable, put your design
effort into making its mistakes cheap, rather than into making it accurate.

### 5.4 What retry actually buys

Suppose the second attempt is *independent* of the first: a different wording of
the query, or a different source. Then

$$ \Prob[\text{both fail}] = p_{\text{bad}} \cdot p'_{\text{bad}} \;\ll\; p_{\text{bad}} $$ (eq:retry-independence)

In plain words: the chance both fail is the two failure chances multiplied. If
each fails 30% of the time, both fail only 9% of the time.

That is why one retry helps so much, and a third helps so little. **Independence
is the assumption everything rests on.** And it is exactly what breaks when the
"retry" is "run the same embedding search again with $k = 20$ instead of $10$". A
retry against the same index with the same query is not a second sample. It is
more of the first one. {{cite:yan2024crag}}'s fallback to web search is a truly
independent attempt, and that is why it works.

The cost is a cascade: {{eq:cascade-cost}}, with retrieval as the escalation
step:

$$ \mathbb{E}[\text{retrievals}] = 1 + \Prob[\hat{r} < \tau] $$ (eq:corrective-cost)

In plain words: every query pays for one retrieval, and the ones that fail the
grade pay for a second.

### 5.5 Abstention is a risk-coverage choice

Abstention does not improve the system. It **moves it along a curve**. This is
{{ch:llm-hallucination}}'s {{eq:risk-coverage}}, with retrieval quality as the
confidence signal:

$$ \text{coverage}(\tau) = \Prob[\hat{r} \ge \tau], \qquad \text{precision}(\tau) = \Prob[\text{correct} \mid \hat{r} \ge \tau] $$ (eq:retrieval-risk-coverage)

*Coverage* is the share of questions the system answers. *Precision* is the share
of its answers that are right.

Raising $\tau$ raises precision and lowers coverage. It *also lowers accuracy*,
because some of the refused questions would have been answered correctly.
(Accuracy here counts right answers out of *all* questions, including refused
ones.) **There is no setting of $\tau$ at which abstention raises accuracy.**
Anyone who reports one has measured precision and called it accuracy.

### 5.6 Whether to retrieve at all

Split queries into two groups. Some the model can answer from its weights
("known", a share $s$ of all queries). The rest need the corpus. There are four
quantities:

$$ a_{pk},\; a_{pu},\; a_{rc},\; \delta $$ (eq:adaptive-quantities)

These are: parametric accuracy (answering from weights) on known queries, the
same on unknown queries, accuracy with retrieval on corpus queries, and $\delta$,
the **distraction penalty**. The distraction penalty is the accuracy you lose when
retrieval fires on a query that did not need it. The two fixed policies score

$$ V_{\text{never}} = s\,a_{pk} + (1-s)\,a_{pu}, \qquad V_{\text{always}} = s\,(a_{pk} - \delta) + (1-s)\,a_{rc} $$ (eq:fixed-policies)

In plain words: "never" uses the model's own knowledge everywhere. "Always"
retrieves everywhere, which helps on corpus queries but costs the distraction
penalty on known ones.

They cross at

$$ s^{*} = \frac{a_{rc} - a_{pu}}{(a_{rc} - a_{pu}) + (\delta)} \cdot \frac{1}{1} \quad\text{solved from } V_{\text{never}} = V_{\text{always}} $$ (eq:policy-crossover)

**$\delta = 0$ makes always-retrieve unbeatable at every mix.** That is why teams
who have never measured $\delta$ think always-retrieve is a safe default. In
reality $\delta > 0$. That is {{ch:llm-long-context}}'s {{eq:u-shape}} and
{{cite:liu2023lost}} turning up as a line in your budget.

A router that is right on each query with accuracy $\rho$ moves you part of the
way toward the oracle: a perfect router, which would score
$V_{\text{oracle}} = s\,a_{pk} + (1-s)\,a_{rc}$. The router is worth having only
when

$$ V_{\text{router}}(\rho) > \max\big(V_{\text{never}},\, V_{\text{always}}\big) $$ (eq:router-breakeven)

{{eq:router-breakeven}} defines a **break-even accuracy** $\rho^{*}$: the lowest
router accuracy that still beats the best fixed policy.
{{sec:9-practical-example}} computes it across different mixes. Its shape is the
useful result. $\rho^{*}$ is **lowest where the two fixed policies score about the
same**, and it rises toward 1 as either one pulls ahead. Meanwhile the room for
improvement over the best fixed policy moves the opposite way. Routing is easy
exactly where it is valuable, and nearly impossible exactly where it is
pointless.

## 6. Mathematical Foundation

### 6.1 The false-positive cost, worked

Take $p_{\text{bad}} = 0.30$: retrieval fails on 30% of queries. Take
$\mathbb{E}[r \mid \text{good}] = 0.85$ and
$\mathbb{E}[r \mid \text{bad}] = 0.15$: good retrievals average 0.85 relevance and
bad ones 0.15. So
$\mathbb{E}[r] = 0.7(0.85) + 0.3(0.15) = 0.64$.

Give the grader a 10% false-positive rate: it flags a good retrieval as bad 10% of
the time. Under **abstention**, the loss is the correct answers you refused:

$$ \Delta_{\text{terminal}} = 0.10 \times 0.70 \times 0.85 = 0.0595 \;\text{accuracy points} $$ (eq:fp-cost-terminal)

In plain words: 10% of the 70% good retrievals get refused, and 85% of those would
have been right. That loses about 6 answers in every 100.

Under **retry**, the same false positives set off a second retrieval, which the
grader compares with the first. You lose the answer only if the grader also picks
a worse second attempt. Say that happens 30% of the time. Then:

$$ \Delta_{\text{recoverable}} \approx 0.10 \times 0.70 \times 0.30 \times (0.85 - 0.50) = 0.0074 \;\text{accuracy points} $$ (eq:fp-cost-recoverable)

**That is a factor of eight, from the same grader.** What you pay instead is
$0.10 \times
0.70 = 7\%$ extra retrieval calls. That is a cost in time and money, not in
correctness.

> **MATH NOTE:** {{eq:fp-cost-recoverable}} assumes the grader's two judgements are
> independent. That flatters retry a little. A grader that misjudges a
> *particular* query for some steady reason will misjudge it twice. The measured
> gap in {{sec:9-practical-example}} is a factor of two, not eight. The difference
> between the two numbers is exactly this correlation. The order survives; the
> size of the effect does not. This is the general danger with independence
> assumptions in retry logic, and it shows up again in {{ch:rag-agentic}}.

### 6.2 Break-even router accuracy

Model a router with accuracy $\rho$ as being right with probability $\rho$, and
getting it exactly backwards otherwise. Its value is

$$ V_{\text{router}}(\rho) = \rho\, V_{\text{oracle}} + (1-\rho)\, V_{\text{anti-oracle}} $$ (eq:router-interpolation)

In plain words: a mix of the perfect router's score and the perfectly wrong
router's score, weighted by how often it is right.

This is a straight line in $\rho$. So you set it equal to the better fixed policy
and solve:

$$ \rho^{*} = \frac{\max(V_{\text{never}}, V_{\text{always}}) - V_{\text{anti}}}{V_{\text{oracle}} - V_{\text{anti}}} $$ (eq:breakeven-solved)

Try the two extremes. With $s = 0.05$ (only 5% known queries) and the listing's
constants, $V_{\text{always}} = 0.787$ while $V_{\text{oracle}} = 0.793$. The top
of the fraction is nearly the bottom, so $\rho^{*} \to 1$. **A router must be
nearly perfect to match a policy that is already within six thousandths of the
best possible.**

With $s = 0.80$: $V_{\text{never}} = 0.712$, $V_{\text{always}} = 0.734$ and
$V_{\text{oracle}} = 0.846$. The best fixed policy is 0.112 below the oracle. So
the top of the fraction is small compared with the bottom, and the break-even
accuracy $\rho^{*}$ falls to about 0.54. That is **barely better than a coin toss.**

So {{eq:breakeven-solved}} explains the shape, not just predicts it. The
break-even accuracy $\rho^{*}$ tracks *how much of the oracle's advantage the better fixed
policy has already captured.* When a fixed policy is nearly the best possible,
routing must be flawless, and it wins nothing.

### 6.3 The order of operations, decided

Put {{eq:retry-independence}} and {{eq:noise-sensitivity}} together. Retry first,
because it is recoverable and because independence makes it effective. Then
abstain on whatever is left, because abstention is the only handler that limits
harm. Formally, the combined policy answers when

$$ \max(\hat{r}, \hat{r}') \ge \tau $$ (eq:composed-policy)

In plain words: answer if either attempt passes the grade.

This answers more questions than $\hat{r} \ge \tau$ alone, at the same $\tau$ and
the same precision. That is **free coverage**. {{sec:9-practical-example}} confirms
it holds at every noise level tested.

## 7. Internal Mechanics

```mermaid {#fig:corrective-loop caption="The branch the standard pipeline is missing. Note the ordering: the recoverable handler (retry) runs first and absorbs the grader's false positives; the terminal handler (abstain) runs last and only on what survives two independent attempts. The retry arrow must reach a DIFFERENT source or a rewritten query, or eq:retry-independence does not hold and the loop buys nothing."}
flowchart TB
    Q["query"] --> RT{"retrieve<br/>at all?"}
    RT -->|"no: parametric"| G2["answer from weights,<br/>marked unsourced"]
    RT -->|"yes"| R["retrieve top-k"]
    R --> J{"grade the<br/>retrieved set"}
    J -->|"pass"| G["generate + cite"]
    J -->|"fail, attempt 1"| RW["rewrite query<br/>or switch source"]
    RW --> R2["retrieve again<br/>(INDEPENDENT attempt)"]
    R2 --> J2{"grade again;<br/>keep better attempt"}
    J2 -->|"pass"| G
    J2 -->|"fail"| AB["abstain"]
    G --> A["answer"]
    G2 --> A
    AB --> A
```

### 7.1 What the grader actually looks at

Roughly in order of cost and quality:

| Signal | Cost | What it misses |
|---|---|---|
| top-1 similarity score | free | scores are not calibrated across queries |
| score gap between rank 1 and rank $k$ | free | nothing about relevance, only about decisiveness |
| cross-encoder score ({{ch:emb-reranking}}) | one small model call | domain shift |
| LLM rubric ("does this passage answer the question?") | one LLM call | position bias, self-preference |
| generation-time self-check ({{cite:asai2023selfrag}}) | folded into generation | needs a trained model |

**Raw similarity scores are the tempting choice, and the wrong one.** A cosine
similarity of 0.72 means different things for different queries. So a fixed
threshold on it ends up measuring how hard the query is, not how good the
retrieval was. The score *gap* is better, because it compares results within the
same query. A cross-encoder is better still, because it was trained to read the
actual question.

### 7.2 What the retry must change

{{eq:retry-independence}} needs a truly different attempt:

- **A rewritten query** ({{ch:rag-query-understanding}}). Different embedding,
  same index. Partly independent.
- **A different retrieval mode**, such as sparse (keyword) search instead of
  dense (embedding) search ({{ch:emb-hybrid}}). More independent.
- **A different corpus**, such as web search or a second system. The most
  independent, and {{cite:yan2024crag}}'s choice.
- **The same query with a larger $k$**. *Not independent at all*, and yet the
  most common "retry" people build.

### 7.3 The routing signal

{{cite:jeong2024adaptiverag}} trains a small classifier. Its labels come from
which strategy actually succeeded on each query. That is the right way to get
labels, because nobody can reliably tell "did this need retrieval?" just by
looking at a query. Cheaper signals also work in practice: whether the query names
an entity, how specific it is, whether it uses words particular to your corpus,
and how confident the model is, token by token, on a draft answer.

## 8. Implementation

The first listing measures grading. It compares answering always, abstaining,
retrying, and retrying then abstaining, as the grader gets noisier.

```python {tier=A name=retrieval-grading-value}
"""Grading retrieval before generating on it, and what the grader's own errors cost.

Every chapter so far has tried to make retrieval better. None has asked what the
system does when retrieval is bad anyway -- and the default answer is the worst
one available: pass the bad context to the generator, which grounds a confident
wrong answer in it and cites the irrelevant documents (ch:rag-generation).

cite:yan2024crag inserts a grader between the two stages. The grader is itself a
classifier with errors, and eq:grading-value says its value depends on those
errors as much as on the retrieval failure rate. This listing measures the whole
decision -- coverage, accuracy, HARM (confident wrong answers), answer precision,
and retrieval cost -- as the grader gets noisier.

Every grading decision here is made on the GRADER's score, never on the true
quality, including the choice between a first and a second attempt. A harness
that peeks at ground truth when picking the better attempt would report a
corrective loop that nobody can build.
"""
import numpy as np

rng = np.random.default_rng(7)

N_QUERY = 60_000
P_BAD = 0.30            # share of queries whose retrieval genuinely fails
TAU = 0.50              # grade threshold


def draw_quality(n):
    """Retrieval quality per query: a bimodal mix, which is what measured
    retrieval looks like -- mostly fine, with a hard tail that is not close."""
    bad = rng.random(n) < P_BAD
    return np.where(bad, rng.beta(1.6, 6.0, n), rng.beta(6.0, 1.6, n))


def grade(q, sigma):
    """The grader observes quality through noise. sigma = 0 is the oracle grader
    the papers implicitly assume."""
    return q if sigma == 0 else q + rng.normal(scale=sigma, size=len(q))


def report(name, q, answer, retrievals):
    """An answered query is correct with probability q. Every wrong answer is
    HARM: fluent, cited, and unmarked as ungrounded."""
    correct = (rng.random(len(q)) < q) & answer
    n_ans = answer.sum()
    print(f"{name:<27}{n_ans / N_QUERY:>10.3f}{correct.sum() / N_QUERY:>11.3f}"
          f"{(n_ans - correct.sum()) / N_QUERY:>10.3f}"
          f"{(correct.sum() / n_ans if n_ans else 0):>12.3f}"
          f"{retrievals / N_QUERY:>12.2f}")


q1 = draw_quality(N_QUERY)
q2 = draw_quality(N_QUERY)          # the second attempt, if one is made
all_yes = np.ones(N_QUERY, dtype=bool)

print(f"{N_QUERY:,} queries; {P_BAD:.0%} with genuinely failed retrieval; "
      f"mean quality {q1.mean():.3f}\n")
print(f"{'policy':<27}{'coverage':>10}{'accuracy':>11}{'harm':>10}"
      f"{'precision':>12}{'retrievals':>12}")
print("-" * 82)

report("generate always", q1, all_yes, N_QUERY)

for sigma in (0.0, 0.10, 0.20, 0.40):
    g1 = grade(q1, sigma)
    passed = g1 >= TAU

    # 1. Abstain on a failing grade. A TERMINAL handler: a false reject costs
    #    the whole answer (eq:terminal-handler).
    report(f"  abstain      s={sigma:.2f}", q1, passed, N_QUERY)

    # 2. Retry on a failing grade, then keep whichever attempt the GRADER
    #    prefers. A RECOVERABLE handler: a false reject costs one retrieval
    #    (eq:recoverable-handler).
    g2 = grade(q2, sigma)
    retried = ~passed
    keep2 = retried & (g2 > g1)
    q_best = np.where(keep2, q2, q1)
    g_best = np.where(keep2, g2, g1)
    n_retr = N_QUERY + retried.sum()
    report(f"  retry        s={sigma:.2f}", q_best, all_yes, n_retr)

    # 3. Retry, then abstain if the surviving attempt still fails the grade
    #    (eq:composed-policy).
    report(f"  retry+abstain s={sigma:.2f}", q_best, g_best >= TAU, n_retr)

print("""
Read the first row as the baseline every RAG tutorial ships. It answers
everything, so coverage is 1.000 and answer precision equals accuracy: about
38% of everything the system says is a confident, cited, wrong answer. There is
no handler, so a failed retrieval is not an error condition -- it is an ordinary
input that produces ordinary-looking output.

Now the oracle rows (s=0.00), which is the regime the papers evaluate in.
Abstention raises answer precision from 0.615 to 0.803 and cuts harm by nearly
two thirds -- and it does that by LOWERING accuracy, from 0.615 to 0.549.
Refusing to answer means refusing some questions you would have got right. That
trade is the entire content of an abstention policy, and which side of it you
want is a product decision, not a modelling one.

Retry improves both axes at once: accuracy 0.750 against 0.615, harm 0.250
against 0.385, for 32% more retrieval calls. It is not a compromise between
answering and abstaining, and it is the same grader doing the deciding. A second
retrieval attempt simply has an independent chance of succeeding where the first
failed, and only the 32% that failed the grade pay for one.

The result worth carrying is what happens as the grader degrades, because the two
handlers degrade at very different rates. From s=0.00 to s=0.40, abstention loses
0.102 of accuracy (0.549 to 0.447) and 0.057 of precision. Retry loses 0.047 of
accuracy (0.750 to 0.703) -- less than half as much.

The reason is structural. Under abstention, a false reject costs the ENTIRE
answer: the grader's mistake is terminal. Under retry, a false reject costs one
extra retrieval, and the grader then gets a second chance to notice it preferred
the wrong attempt. Same grader, same error rate, one-quarter of the damage.

State it as a design rule, because it generalises well past retrieval: WHEN THE
DECIDER IS UNRELIABLE, MAKE ITS MISTAKES RECOVERABLE. A terminal handler inherits
the decider's error rate; a recoverable handler absorbs it.

Finally, compare the third row of each block against the first. At every noise
level, retry-then-abstain dominates abstain-alone on coverage and accuracy at
essentially identical precision -- at s=0.40 it is 0.842 coverage and 0.628
accuracy against 0.599 and 0.447, with precision 0.745 against 0.746. Retrying
BEFORE abstaining buys back most of the coverage abstention gives up and costs
nothing in precision to do it. If you implement one thing from this chapter, it
is that ordering.""")
```

The second listing moves the decision earlier: not *what to do when retrieval
failed*, but *whether to retrieve*.

```python {tier=A name=adaptive-retrieval-routing}
"""Should retrieval happen at all? The break-even accuracy of a router.

ch:rag-why treated retrieval as the architecture. cite:jeong2024adaptiverag treats
it as a DECISION -- always-retrieve is a policy, and like any policy it can be
wrong. Retrieval costs latency and context budget, and on a query the model
already answers well it costs accuracy too, because irrelevant retrieved text
displaces attention (ch:llm-long-context) and invites the model to ground on it.

A router that predicts the query type recovers the best of both fixed policies,
minus its own error rate. eq:router-breakeven says a router must clear a
computable accuracy before it beats simply picking the better fixed policy, and
that threshold depends on the query MIX. This listing computes it.
"""
import numpy as np

rng = np.random.default_rng(31)

N = 120_000

A_PARAM_KNOWN = 0.86    # accuracy answering from weights, on what the model knows
A_PARAM_UNKNOWN = 0.12  # accuracy answering from weights, on corpus-specific facts
A_RETR_CORPUS = 0.79    # accuracy with retrieval, when the corpus has the answer
DISTRACTION = 0.14      # accuracy lost when irrelevant context is retrieved anyway


def evaluate(known, route_retrieve):
    """known: query is answerable from the model's own weights.
    route_retrieve: whether this query is sent to the retriever."""
    a = np.where(
        route_retrieve,
        np.where(known, A_PARAM_KNOWN - DISTRACTION, A_RETR_CORPUS),
        np.where(known, A_PARAM_KNOWN, A_PARAM_UNKNOWN),
    )
    return a.mean(), route_retrieve.mean()


def router(known, accuracy):
    """A classifier that predicts 'needs retrieval' (i.e. not known) with the
    given per-query accuracy. At 0.5 it is a coin; at 1.0 it is the oracle."""
    correct = rng.random(len(known)) < accuracy
    return np.where(correct, ~known, known)


print(f"{N:,} queries. Answering from weights: {A_PARAM_KNOWN:.2f} on what the "
      f"model knows,\n{A_PARAM_UNKNOWN:.2f} on corpus-specific facts. With "
      f"retrieval: {A_RETR_CORPUS:.2f} on corpus facts,\nand a {DISTRACTION:.2f} "
      f"distraction penalty when retrieval fires on a query it was not needed for.\n")

print(f"{'known share':>12}{'never':>9}{'always':>9}{'oracle':>9}"
      f"{'r=0.70':>9}{'r=0.85':>9}{'r=0.95':>9}{'break-even r':>15}")
print("-" * 81)

for share_known in (0.05, 0.20, 0.40, 0.60, 0.80, 0.90):
    known = rng.random(N) < share_known
    never, _ = evaluate(known, np.zeros(N, dtype=bool))
    always, _ = evaluate(known, np.ones(N, dtype=bool))
    oracle, _ = evaluate(known, ~known)
    best_fixed = max(never, always)

    routed = {r: evaluate(known, router(known, r))[0] for r in (0.70, 0.85, 0.95)}

    # The router accuracy at which routing first beats the better fixed policy
    # (eq:breakeven-solved), found by bisection rather than by the formula, so
    # the two can be checked against each other.
    lo, hi = 0.50, 1.00
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if evaluate(known, router(known, mid))[0] >= best_fixed:
            hi = mid
        else:
            lo = mid
    breakeven = hi

    print(f"{share_known:>12.2f}{never:>9.3f}{always:>9.3f}{oracle:>9.3f}"
          f"{routed[0.70]:>9.3f}{routed[0.85]:>9.3f}{routed[0.95]:>9.3f}"
          f"{breakeven:>15.3f}")

print("""
Start with the two fixed policies. At a 5% known share always-retrieve wins by a
mile, 0.787 against 0.156. By a 90% known share the ordering has REVERSED --
never-retrieve scores 0.786 against always-retrieve's 0.727 -- because on a query
the model already answers, firing the retriever spends latency and budget to lose
accuracy. Neither policy is a default. Both are bets on a mix, and the bet flips
at a known share of about 0.83 for these numbers.

The distraction penalty is what makes always-retrieve loseable at all, and it is
the term most pipelines assume is zero. It is not: retrieved text that does not
answer the question still occupies the context window, still carries the
authority of having been retrieved, and still invites the model to ground on it
(ch:llm-hallucination). Set DISTRACTION to 0 and always-retrieve wins at every
mix -- which is precisely why teams who have never measured it believe it does.

Now read the break-even column together with the oracle column, because the two
tell one story and it is not the story routing is usually sold with.

Where one fixed policy dominates, routing is BOTH hard and pointless. At a 5%
known share the router must be right 98.9% of the time merely to match
always-retrieve -- and a PERFECT router would score 0.793 against
always-retrieve's 0.787, so the entire prize is six thousandths of accuracy. You
would be building a classifier that must be near-flawless in order to win almost
nothing.

Where the fixed policies are close, routing is both easy and valuable. At an 80%
known share the two are nearly tied (0.734 and 0.712), break-even falls to 0.542
-- barely better than a coin -- and the oracle scores 0.846, so perfect routing is
worth 0.112 of accuracy, nearly twenty times the prize at the other end.

The difficulty of routing and the value of routing move in OPPOSITE directions,
and both are determined by one measurable quantity: the query mix. So the
adaptive-RAG decision does not start with a classifier. It starts with an
afternoon spent labelling two hundred real queries for whether the corpus was
needed. If that sample comes back 95% corpus-dependent, the correct adaptive
policy is to always retrieve, and a router is a component that can only cost
you.""")
```

## 9. Practical Example

**The cost of having no handler.** The baseline row is the pipeline in every RAG
tutorial. Coverage is 1.000, accuracy is 0.615, and **harm is 0.385**. Answer
precision equals accuracy, because the system never declines. So **38% of
everything it says is confident, cited and wrong.** That is not a rare edge case.
It is the usual outcome for the 30% of queries whose retrieval failed, added up.

**Abstention buys precision with accuracy.** With a perfect grader, precision
rises from 0.615 to **0.803**, and harm falls from 0.385 to 0.135. But accuracy
*falls*, from 0.615 to 0.549. Refusing to answer means refusing some questions you
would have got right. That is {{eq:retrieval-risk-coverage}}, and no threshold
escapes it.

**Retry improves both at once.** Accuracy goes from 0.615 to **0.750**, and harm
from 0.385 to 0.250, for **32% more retrieval calls** ({{eq:corrective-cost}}).
This is not a compromise between answering and abstaining. It is the same grader
used differently, taking advantage of {{eq:retry-independence}}.

**The main result is how fast each handler gets worse.** From $\sigma = 0$ to $\sigma =
0.40$:

| Handler | accuracy at $\sigma=0$ | at $\sigma=0.40$ | lost |
|---|---|---|---|
| abstain (terminal) | 0.549 | 0.447 | **0.102** |
| retry (recoverable) | 0.750 | 0.703 | **0.047** |

**The same grader, with the same error rate, does less than half the damage when
its mistakes are recoverable.** That is {{eq:noise-sensitivity}}, measured. The
mechanism is exactly {{eq:terminal-handler}} against {{eq:recoverable-handler}}.
A false reject costs an answer under abstention, and one retrieval call under
retry.

> **IMPORTANT:** {{eq:fp-cost-recoverable}} predicted a factor of eight, and the
> measurement gives a factor of two. The gap comes from the independence
> assumption in {{sec:6-mathematical-foundation}}'s MATH NOTE. A grader that
> misjudges a particular query tends to misjudge it twice, so the two attempts
> are not independent draws. **The order survives, and the size of the effect
> does not.** That is the right way to read every retry argument in this book,
> including {{ch:rag-agentic}}'s.

**And the combined policy is close to free.** At every noise level,
retry-then-abstain beats abstain-alone on coverage and accuracy, at almost the
same precision. At $\sigma = 0.40$: coverage 0.842 against 0.599, accuracy 0.628
against 0.447, and precision 0.745 against 0.746. **Retrying before abstaining
wins back most of the coverage that abstention gives up, and pays nothing in
precision for it.** That is {{eq:composed-policy}}. If one thing from this chapter
reaches production, it should be that order.

**Whether to retrieve at all.** In the second listing, the fixed policies swap
places. Always-retrieve wins 0.787 to 0.156 when 5% of queries are known. It
*loses* 0.727 to 0.786 at 90%. For these constants the crossover is near
$s = 0.83$. **The distraction penalty is what makes it possible for
always-retrieve to lose.** Set it to zero and always-retrieve wins at every mix.
That is exactly why it looks like a default to anyone who has not measured it.

**The break-even column is the finding.** At a 5% known share, a router must be
right **98.9%** of the time just to match always-retrieve. And a *perfect* router
would gain only 0.006 accuracy. At an 80% known share, break-even falls to
**0.542**, barely better than a coin. And a perfect router gains **0.112**, nearly
twenty times as much.

**Routing is hardest exactly where it is worthless, and easiest exactly where it
is valuable.** {{eq:breakeven-solved}} explains why. The break-even accuracy $\rho^{*}$
tracks how much of the oracle's advantage the better fixed policy has already
captured. So the adaptive-RAG decision does not begin with a classifier. It begins
with labelling two hundred real queries for whether the corpus was needed. If that
sample comes back 95% corpus-dependent, the correct adaptive policy is `always
retrieve`, and a router can only cost you.

## 10. Production Considerations

**Add the branch before you tune anything else.** A system with no handler for
failed retrieval does not have a retrieval-quality problem. It has a missing error
path, and no amount of chunking work makes up for that.

**Order the handlers: retry, then abstain.** {{eq:composed-policy}} gives you free
coverage at equal precision.

**Make the retry independent** ({{eq:retry-independence}}). A larger $k$ against
the same index with the same query is not a retry. A different source is.

**Measure how often the grader is wrong, not just whether you have one.**
$\sigma$ is a setting of your system. Label two hundred (query, retrieved set)
pairs by hand and compute the confusion matrix: the table of right and wrong
calls of each kind.

**Measure the distraction penalty $\delta$.** Run your evaluation set twice, with
retrieval forced on and forced off. Compare the two on the queries the model
answers correctly without retrieval. Almost nobody has this number, and you cannot
work out {{eq:fixed-policies}} without it.

**Label the query mix before you build a router.** Two hundred queries, one
afternoon. It decides whether the router is worth writing at all.

**Log which handler fired, for each query.** Four numbers tell you whether the
loop is working or just spinning: the grade pass rate, the retry rate, the abstain
rate, and how often the retry succeeds.

**Cap the loop at one retry**, unless you have measured that a second retry is
independent of the first. {{eq:retry-independence}} wears off fast.

**Budget for the tail.** {{eq:corrective-cost}} makes the p99 latency (the
slowest 1% of queries) roughly double the p50 latency (the typical query), for the
queries that retry. Set the timeout on the whole loop, not on each retrieval.

## 11. Common Mistakes

**Shipping a pipeline with no failure path at all.** This is the default, and it
is the mistake this chapter exists for.

**Grading on raw similarity scores.** They are not calibrated across queries, so a
fixed threshold ends up grading how hard the query is.

**Abstaining first.** That puts the terminal handler first in line, with the most
exposure to grader error.

**A "retry" that re-runs the same query** against the same index.
{{eq:retry-independence}} does not hold, and the loop buys nothing but delay.

**Reporting precision as accuracy** after adding abstention. The number went up
only because the bottom of the fraction went down.

**Assuming the distraction penalty is zero.** That makes always-retrieve look
free.

**Building a router before measuring the mix**, then finding that break-even was
0.99.

**Corrective loops with no limit.** "Retry until the grade passes" has no cost
ceiling. On a query whose answer is simply not in the corpus, it never stops. That
is {{ch:rag-agentic}}'s termination problem, arriving early.

## 12. Failure Modes

**Grader collapse.** The grader passes everything, or nothing, because its
threshold was tuned on a different kind of retrieval output. Symptom: the retry
rate sits at 0% or 100%. Detect it by setting an alert on the pass rate itself.

**Retry thrashing.** The rewrite produces a query too close to the original, so
the second attempt fails in the same way. Symptom: a high retry rate with almost
no retry successes. Detect it by logging both numbers.

**Abstention creep.** The threshold is set for safety. Then coverage quietly falls
as the corpus drifts, and users stop asking because the system stopped
answering. Symptom: coverage trending down while the spread of grades shifts.

**Distraction on known queries.** The system got *worse* after RAG was added, on
exactly the questions it used to answer. Symptom: the drop is concentrated on
general-knowledge queries. Diagnose it by turning retrieval off for that group.

**Router miscalibration after a model upgrade.** The new model knows more, so the
known share moved, so the router's training labels are out of date.
{{eq:policy-crossover}} moved and nobody recomputed it.

**Correct abstention read as a bug.** The system rightly declines a question whose
answer really is absent. A user reports it, and someone lowers the threshold.
**Review abstentions against whether the answer actually existed.** Otherwise
the feedback loop wrecks the handler.

## 13. Alternatives

| Alternative | What it trades | When it wins |
|---|---|---|
| Self-RAG's reflection tokens ({{cite:asai2023selfrag}}) | needs a fine-tuned model | when you control training; folds grading into generation at no extra call |
| FLARE's forward-looking retrieval ({{cite:jiang2023flare}}) | retrieves mid-generation, more calls | long generations where needs appear as writing proceeds |
| Reranker score as the grade ({{ch:emb-reranking}}) | less semantic than an LLM rubric | already have the reranker; near-free |
| Post-hoc verification ({{ch:rag-generation}}) | catches it after generating, wasting the call | when abstention is unacceptable and correction is cheap |
| Query-complexity routing ({{cite:jeong2024adaptiverag}}) | a classifier to train and maintain | balanced query mixes only ({{eq:router-breakeven}}) |
| Just widen $k$ | more context, {{eq:u-shape}} exposure | when the grader would be more expensive than the tokens |

**The last row is a real option, and worth saying plainly.** Suppose a grading
call costs more than doubling $k$, and {{eq:marginal-chunk-value}} says the extra
chunks do no harm. Then widening $k$ is the cheaper fix. Grading pays off when
context is expensive or when harm is expensive. And harm usually is.

## 14. Evaluation

**Report coverage, accuracy and precision separately.** They move in different
directions, and any one of them alone misleads. This is the single most common
reporting error in corrective-RAG results.

**Report harm, not just error.** A confident, cited wrong answer and a "don't
know" both fail to answer. They are not equally bad.

**Evaluate the grader as a classifier**: precision, recall, and the confusion
matrix against retrieval quality labelled by hand. The end-to-end number mixes it
up with everything else.

**Check that the retry is independent.** Measure how often the second attempt
succeeds *on queries where the first failed*. If that matches the normal success
rate, the retry is independent. If it is far lower, it is not.

**Measure the distraction penalty** as its own experiment.

**Use reference-free groundedness ({{cite:es2023ragas}}) as a monitor, not as an
evaluation.** "Reference-free" means it scores answers without a known correct
answer to compare against. It catches regressions. It does not prove quality, and
its judge model carries the caveats {{part:25}} describes.

## 15. Advanced Concepts

**Learned reflection.** {{maturity:EMERGING}} {{cite:asai2023selfrag}} trains the
model to output its own "retrieve" and "critique" tokens. This folds
{{eq:grading-value}}'s branch into the text generation itself. It removes the
extra call, and it ties the grader to the generator. That is efficient. But it also
means a generator that is confidently wrong is also confidently *graded* wrong.

**Retrieval during generation.** {{maturity:EMERGING}}
{{cite:jiang2023flare}} triggers retrieval whenever the model is unsure about the
next sentence it is about to write. That makes the decision continuous, rather
than once per query. It is the natural extension of this chapter's branch. It is
also where the corrective loop starts turning into {{ch:rag-agentic}}'s loop.

**The recoverability principle beyond RAG.** {{eq:noise-sensitivity}} says this:
an unreliable decider paired with an action that is cheap to undo makes a good
system, and paired with an action that cannot be undone makes a bad one. The same
argument lies behind optimistic concurrency, speculative decoding, and, in
{{part:17}}, why an agent should be allowed to retry a read but never a write.

**Thresholds as a product decision.** {{maturity:MATURE}} $\tau$ is not just a
tuning constant. It is where a business decides how it wants to be wrong.
Different users of one system may want different points on
{{eq:retrieval-risk-coverage}}'s curve. A doctor and a marketer should not share a
threshold.

**The distraction penalty is a model property, and it is improving.**
{{maturity:EMERGING}} As models get better at ignoring irrelevant context,
$\delta$ falls, {{eq:policy-crossover}} moves, and the case for routing gets
weaker. This conclusion has an expiry date. The right response is to measure
$\delta$ again on every model upgrade, rather than to reread the literature.

## 16. Connection to Previous Chapters

{{ch:llm-hallucination}}'s {{eq:risk-coverage}} is {{eq:retrieval-risk-coverage}}
with retrieval quality as the confidence signal. Its abstention material is this
chapter's terminal handler. {{ch:llm-routing}}'s {{eq:cascade-cost}} and its
escalation threshold are {{eq:corrective-cost}} and {{eq:router-breakeven}}: the
same decision, with a retriever in place of a larger model.
{{ch:rag-generation}} explains why an ungrounded answer arrives *with citations*.
That is what makes {{eq:harm-rate}}'s harm harmful.
{{ch:rag-query-understanding}}'s rewrite is how the retry works, and
{{ch:emb-hybrid}}'s second retrieval mode is how to make it independent.
{{ch:llm-long-context}}'s {{eq:u-shape}} is where the distraction penalty comes
from. {{ch:rag-graph}}'s local/global router has the same shape as
{{eq:router-breakeven}}. And {{ch:rag-agentic}} is what this chapter's loop turns
into when the number of rounds is no longer fixed at one.

## 17. Exercises

1. Derive {{eq:breakeven-solved}} from {{eq:router-interpolation}}. Say what
   $V_{\text{anti}}$ is.
2. Use {{eq:fixed-policies}} to compute the crossover $s^{*}$ for the listing's
   constants. Check it against the measured table.
3. In `retrieval-grading-value`, make the grader's two readings *correlated*, by
   giving them a shared bias for each query. How much of the retry advantage
   survives?
4. Sweep `TAU` in the same listing and plot coverage against precision. Where is
   the knee (the bend in the curve), and what would move it?
5. Add a third attempt. Measure the extra gain and relate it to
   {{eq:retry-independence}}.
6. In `adaptive-retrieval-routing`, set `DISTRACTION = 0`. Which column changes
   most? What does that say about pipelines that never measured it?
7. Make the router's accuracy depend on query type, so it is better at spotting
   corpus queries than parametric ones. Does break-even rise or fall?
8. Design the distraction-penalty experiment for a real system. What is the
   control, and which group of queries do you measure on?

## 18. Interview Questions

1. What does a standard RAG pipeline do when retrieval fails?
2. Why is a wrong answer from bad retrieval worse than no answer?
3. What is a retrieval grader, and what does it cost?
4. Why should retry come before abstention?
5. Define a terminal handler and a recoverable handler. Say why the difference
   matters when the decider is unreliable.
6. What makes a retry independent, and why does independence matter?
7. Your abstention rate is 40% and users are unhappy. What do you measure?
8. What is the distraction penalty, and how would you measure it?
9. When is a query-complexity router not worth building?
10. Your RAG system got worse on general-knowledge questions after launch.
    Diagnose it.

## 19. Research Questions

1. {{eq:retry-independence}} assumes the attempts are independent. Can retrieval
   independence be *measured* cheaply, so a system knows whether a retry is worth
   making?
2. Grader errors are correlated across attempts on the same query. Is there a
   rewrite strategy that breaks that correlation on purpose?
3. {{eq:breakeven-solved}} treats router accuracy as the same for every query.
   What is the right analysis when the router is accurate on easy queries and poor
   on the hard ones that matter?
4. The distraction penalty falls as models improve. Is there a scaling law for
   it, and does it predict when routing stops paying?
5. Can the grade, the retry decision and the abstention decision be trained
   together, against one final goal that weights harm, instead of being tuned as
   three separate thresholds?

## 20. Chapter Summary

**A standard RAG pipeline has no error condition.** Similarity search always
returns $k$ chunks, so a failed retrieval looks the same as a successful one.
{{eq:no-handler}} generates from it either way. At a 30% failure rate, **38% of
everything the system says is confident, cited and wrong.**

**Grading adds the missing branch. The grader's own error rate is a main term**
({{eq:grading-value}}), and papers evaluate it at zero. The cost of that error is
scaled by what the handler does with a false positive. That makes the choice of
handler, not the accuracy of the grader, the most important design decision.

**Terminal handlers inherit the decider's errors. Recoverable handlers absorb
them.** Abstention is terminal: a false reject costs the whole answer. Retry is
recoverable: a false reject costs one retrieval. Over the same noise sweep,
abstention loses **0.102** of accuracy and retry loses **0.047**, less than half.
That is {{eq:noise-sensitivity}}, and the design rule reaches well beyond
retrieval: **when the decider is unreliable, make its mistakes cheap rather than
making it accurate.**

**So the order is retry, then abstain**, and combining them costs almost
nothing. At every noise level, the combination beat abstention alone on coverage
and accuracy, at the same precision. Retry works because a *different* attempt has
an independent chance of success ({{eq:retry-independence}}). That is exactly why
re-running the same query with a larger $k$ is not a retry.

**Abstention never raises accuracy.** It moves the system along
{{eq:retrieval-risk-coverage}}'s curve, buying precision with coverage. Reporting
the precision gain as an accuracy gain is the field's most common way of
overselling these results.

**And retrieval itself is a decision.** {{eq:fixed-policies}} shows
always-retrieve winning 0.787 to 0.156 at one query mix, and *losing* 0.727 to
0.786 at another. The distraction penalty $\delta$ is the term that makes losing
possible, and $\delta$ is the number almost nobody measures.

**The break-even analysis is the practical result.** A router needs **98.9%**
accuracy to be worth anything when one fixed policy dominates. It needs only
**54.2%** when the two are close. Meanwhile the prize moves the other way: 0.006
against 0.112. **Routing is hardest exactly where it is worthless.** So the first
thing an adaptive-RAG project should produce is not a classifier. It is two
hundred labelled queries.

## 21. Further Reading

{{cite:yan2024crag}} for the corrective loop. Notice that its fallback to web
search is what makes the retry *independent*. That is the part most
re-implementations drop.
{{cite:asai2023selfrag}} for folding the grade into generation, and for the
trade-off that comes with tying grader and generator together.
{{cite:jeong2024adaptiverag}} for query-complexity routing. Read it alongside
{{eq:router-breakeven}}: the paper's gains are real, but they are gains on one
particular query mix.
{{cite:jiang2023flare}} for making the decision continuous, and as the bridge
into {{ch:rag-agentic}}.
{{cite:liu2023lost}} for how the distraction penalty arises.
{{cite:es2023ragas}} for the reference-free metrics that make grading measurable
in production, with {{part:25}}'s caveats about judge models attached.
{{cite:gao2023ragsurvey}} places corrective and adaptive RAG in the standard map
of the field, under "modular RAG".
