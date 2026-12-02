---
id: ops-versioning
number: 206
part: XXIV
tier: full
status: draft
requires: [period-destroys-attribution, rework-cost-is-set-by-detection-lateness,
           derived-copies-multiply-contradiction, semantic-failure-has-no-instrument]
provides: [reproducibility-is-a-product-over-artefacts, partial-coverage-buys-little,
           diagnosis-cost-grows-with-unpinned-artefacts,
           reproducibility-and-diagnosability-order-differently]
citations: [sculley2015, breck2017, paleyes2020deployment, gama2014]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- List the *artefacts* that decide how an AI system behaves. An artefact here is any stored
  thing the system depends on: code, model weights, a prompt, a document collection, a
  setting. You will also tell apart the ones that version control (tools like git) was
  designed for and the ones it was not.
- Compute *reproducibility* — the chance you can re-run a past request and get the same
  answer — as a product over how well each artefact is covered. You will also explain why it
  fails at its weakest term.
- Show why a versioning programme that is only partly finished buys almost nothing. You will
  also show why the same list of work, justified as tooling for handling incidents, pays off
  step by step.
- Compute the *candidate space* a diagnosis has to search — the number of possible
  explanations for a change — and connect it to the lifecycle period from the last chapter.
- Explain why aiming for reproducibility and aiming for *diagnosability* (how easily you can
  find a cause) put the same tasks in different orders.

## 2. Why This Matters

{{ch:ops-lifecycle}} ended on *attribution*, meaning working out which change caused an
effect. At a 35-day period, fifteen changes are in flight, so a metric movement has fifteen
suspects. This chapter looks at what sits underneath those fifteen. The answer is worse than
the count suggests.

An AI system's behaviour is decided by artefacts that normal version control does not cover.
{{sec:9-practical-example}} lists ten and measures how well each is usually covered.
Application code is versioned **99%** of the time. The retrieval corpus — the collection of
documents the system searches to find helpful context — is versioned **12%** of the time.
To reproduce a past run, *every* artefact that shaped it must have been pinned (saved in a
fixed, recorded version). So reproducibility is a product, and it comes out at **0.27%**
({{eq:reproducibility-is-a-product-over-artefacts}}). In plain words: about one past answer
in three hundred and seventy could be rebuilt exactly.

That has an awkward result for planning. Half the effort of a full versioning programme buys
**10.30%** reproducibility, against **100%** for the complete programme
({{eq:partial-coverage-buys-little}}). There is no "eighty-twenty" here — no getting 80% of
the value from 20% of the work — because a product needs every term.

But the same list of work, justified differently, pays off differently. The cost of a
diagnosis is the *logarithm* of the candidate space. A logarithm grows very slowly and turns
multiplying into adding. So each artefact you pin removes its own share of the cost, on its
own. In the worked example the candidate space is **66,960** combinations
({{eq:diagnosis-cost-grows-with-unpinned-artefacts}}). **Reproducibility is
all-or-nothing; diagnosability is incremental.** The two put the same work in different
orders ({{eq:reproducibility-and-diagnosability-order-differently}}).

## 3. Prerequisites

You need {{eq:period-destroys-attribution}} from {{ch:ops-lifecycle}}. The number of
different values each artefact took depends on the time window you look back over. That
window is the loop period. The two results multiply together.

{{eq:rework-cost-is-set-by-detection-lateness}} from the same chapter explains why you pay
this cost during incidents, not at the moment you make a change.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} is the same corpus
problem seen from the side of consistency (do all copies agree?). Here it is seen from the
side of reproducibility. Both conclude that the corpus is the artefact nobody tracks.

{{eq:semantic-failure-has-no-instrument}} is why the problem being diagnosed was noticed
late in the first place. A *semantic* failure — the system runs but gives worse answers —
has no standard alarm.

## 4. Intuitive Explanation

Start with a question that sounds simple and is not. What would you need to have recorded
to reproduce, exactly, an answer your system gave three weeks ago?

The code, obviously. The model weights, or the provider's model version if you did not host
the model yourself. So far this is ordinary software, and ordinary tools cover it.

Now keep going. The *system prompt* — the hidden instructions given to the model before
every request. It lives in a string, was edited twice last week, and is not in any
changelog. The *tool schemas* — the descriptions of the tools the model can call — which
were regenerated when someone added a field. The retrieval corpus, which has had documents
added and removed all the time and has no snapshot. The *index* built over that corpus (the
search structure that makes lookups fast), rebuilt on a schedule nobody wrote down. The
*decoding temperature* — a setting that controls how random the model's word choices are —
which someone tuned. The evaluation set you compared against, which grew.

Each of those changes the answer. Miss any one of them and you cannot reproduce the run. Not
roughly, not "close enough". You get a different answer and cannot say why.

That is the shape of the problem, and the shape is what makes it hard. **Reproducibility
is a conjunction.** A conjunction is an "and": this AND this AND this must all hold. Every
artefact must be pinned. So the chance of reproducing a past run is a product of how well
each one is covered. And a product of ten mostly-good numbers is a bad number. Four of the
ten artefacts in {{sec:9-practical-example}} are covered above 90%, and the product is under
one percent. Think of a chain with ten links. It does not matter that most links are strong.
One weak link and the chain breaks.

This is the fourth or fifth time this book has met that arithmetic — {{ch:ag-loop}}'s
chain, {{ch:sd-retrieval-agents}}'s fan-out, {{ch:inf-distributed}}'s failure domain. It
behaves the same way every time. The feeling that "most of it is fine" is exactly the
feeling a product punishes.

Now the planning consequence, which is truly awkward. Most engineering projects are still
useful when half done. This one is not. Half the effort buys a tenth of the result, because
whatever you did not finish caps the product. Suppose a versioning project loses its
*sponsor* (the manager paying for it) halfway through. It will have produced very little
that a reproducibility check would give credit for.

That is a hard thing to propose to a sponsor. It is why the second half of this chapter
matters. There is another way to justify exactly the same work, and it has the opposite
shape.

Think about what you actually do during an *incident* — a time when something in production
has gone wrong. You want to know what changed. Every un-pinned artefact adds a set of
possibilities you have to narrow down. And the possibilities multiply. In the worked
example, seven unpinned artefacts give sixty-seven thousand combinations.

Nobody searches sixty-seven thousand hypotheses. What happens instead is this. The team tries
the two or three ideas they can think of. None of them is right. The investigation quietly
stops. **The consequence of a large candidate space is not a long search. It is an
abandoned one.**

Here the arithmetic is kinder. Search cost is logarithmic in the size of the space. So each
artefact you pin removes its own share of the cost, no matter what else is pinned. Every step
pays. Justify the same backlog as incident tooling instead of as reproducibility, and it
becomes something you can fund one item at a time. And, as it happens, it builds the same
thing.

## 5. Formal Explanation

**Reproducibility.** Let the system's behaviour be decided by artefacts
$a \in A$. Artefact $a$ has *influence* $\iota_a$ — the chance that a change to it alters
the output. It also has *coverage* $\kappa_a$ — the chance that it was pinned. A past run
reproduces if, for every artefact, either it was pinned or its unrecorded change made no
difference:

$$ \Pi \;=\; \prod_{a \in A}\Bigl(\kappa_a + (1 - \kappa_a)(1 - \iota_a)\Bigr) $$ (eq:reproducibility-is-a-product-over-artefacts)

In words: for each artefact, the chance it is safe is "it was pinned" plus "it was not
pinned, but changing it did not matter". Multiply those chances across all artefacts.

Each term is at most one, so **$\Pi$ is bounded above by every individual term**. The
artefact with the smallest term caps the whole product, whatever the others are. That is the
formal version of "one gap is enough."

Define artefact $a$'s **exposure** as $\iota_a(1 - \kappa_a)$ — its influence times the share
that is not covered. In plain words, exposure is how likely this artefact is to have quietly
changed the answer. Raising $\kappa_a$ to one multiplies $\Pi$ by
$1/(\kappa_a + (1-\kappa_a)(1-\iota_a))$. That factor gets larger as exposure gets larger.
So the most exposed artefact gives the biggest single boost when you fix it.

**Partial coverage.** Suppose you fix artefacts in some order. After covering a subset $S$,
reproducibility is $\Pi(S)$. Because $\Pi$ is a product, the fraction of the final value you
have reached is

$$ \frac{\Pi(S)}{\Pi(A)} \;=\; \prod_{a \notin S}\Bigl(\kappa_a + (1-\kappa_a)(1-\iota_a)\Bigr) $$ (eq:partial-coverage-buys-little)

**which depends only on what is left, not on what is done.** So you measure progress by the
gaps that remain. The value curve is *convex*: it stays nearly flat and then shoots up only
when the last items are finished. {{sec:9-practical-example}} measures 10.30% at half the
effort.

**Diagnosis.** During a window of length $T$, artefact $a$ took $v_a(T)$ different values.
A pinned artefact contributes one known value. An unpinned one contributes $v_a$ possible
values. The candidate space is

$$ N \;=\; \prod_{a \text{ unpinned}} v_a(T) $$ (eq:diagnosis-cost-grows-with-unpinned-artefacts)

In words: multiply together the number of possible values of every unpinned artefact. That
is how many combinations could explain what you see.

Diagnosis time, if your search can *bisect* (cut the possibilities in half with each test),
is $c\log_2 N$. Here c is the hours one test takes. Since $\log N = \sum \log v_a$,
**pinning artefact $a$ removes exactly $c\log_2 v_a$ hours, whatever else is pinned**. That is
an additive contribution that does not depend on order.

That is the structural difference between the two goals. Reproducibility is $\Pi$.
Diagnosability is $\log \Pi^{-1}$. The first multiplies and the second adds, so:

$$ \text{rank}_{\text{repro}}(a) \propto \iota_a(1-\kappa_a), \qquad \text{rank}_{\text{diag}}(a) \propto \frac{\log v_a}{e_a} $$ (eq:reproducibility-and-diagnosability-order-differently)

for effort $e_a$. In words: for reproducibility you rank artefacts by exposure. For
diagnosability you rank them by hours saved per unit of effort. **The two orderings differ.**
{{sec:9-practical-example}} finds the retrieval corpus first by exposure and sixth by payback.

## 6. Mathematical Foundation

The link to {{ch:ops-lifecycle}}'s period is worth working through. It is the most useful
combination in the chapter.

For an artefact that changes at a steady rate $r_a$, the value count $v_a(T)$ grows roughly
in proportion to the window: $v_a(T) \approx r_a T$. So the candidate space is

$$ N(T) \;=\; \prod_{a \text{ unpinned}} r_a T \;=\; T^{|U|}\prod_{a \in U} r_a $$

where $U$ is the set of unpinned artefacts. **The candidate space grows as the period raised
to the power of the number of unpinned artefacts.** With seven unpinned, doubling the period
multiplies the space by $2^7 = 128$. In plain words: twice as long a window means 128 times
as many suspects.

Diagnosis time is $c\log_2 N = c\bigl(|U|\log_2 T + \sum\log_2 r_a\bigr)$. So it grows
**linearly in the number of unpinned artefacts and logarithmically in the period**. That
imbalance is useful. Pinning an artefact removes a term from a sum that the period
multiplies, so the two fixes work well together. Shortening the period helps every unpinned
artefact at once. Pinning an artefact takes it out of the period's reach for good.

{{sec:9-practical-example}} measures the period effect at **16×** the candidate space
between a 3-day and a 35-day window. But diagnosis hours grow only **1.3×**, because of the
logarithm. So, judged on diagnosis time alone, the period matters less than the number of
unpinned artefacts. That is a useful order for a team that can only do one of the two.

One warning about the log model. It assumes the search can bisect. That needs the candidate
space to be *orderable*: you can test "was it before or after this point?". This works for
artefacts ordered in time. It fails for a set of independent configuration values, where the
search is closer to checking each one in turn. The honest reading is that
$c\log_2 N$ is a lower bound, and the truth lies between it and $cN$. That makes the case for
pinning stronger, not weaker.

## 7. Internal Mechanics

**Why the corpus is the hardest artefact.** Pinning it means *content-addressing* every
document that went into the index at build time. Content-addressing means naming each
document by a fingerprint (a hash) of its exact contents, so any change gives a new name.
That is a snapshot of a collection that keeps changing, not a commit of one file. Storage is
cheap; the plumbing is not. The corpus is usually assembled from several upstream systems,
and none of them was built to produce a fixed, unchangeable version. This is
{{eq:derived-copies-multiply-contradiction}}'s chain of derived copies again. The same
depth that made staleness expensive makes versioning expensive.

**Why the system prompt is the easiest and the most neglected.** It is a string. Putting it
in a repository next to the code takes an afternoon, and {{sec:9-practical-example}} ranks
it second by payback. It gets neglected because it does not feel like code. It is edited by
people who are not committing to the repository, often through a web console. The change
never passes a review that would have caught it. This is exactly {{cite:sculley2015}}'s
configuration debt, with a shorter feedback loop and a larger *blast radius* (more users hit
when it goes wrong).

**Model version is the artefact with the highest payback and the least control.** When a
provider updates a model behind a stable name, the artefact changed and nobody on your team
did anything. Pinning it means asking for a dated version where the provider offers one. Where
they do not, it means recording the response metadata. That is cheap, and it turns a change
you could not see into one you have recorded.

**Why coverage numbers are too hopeful.** A team that says it versions its evaluation set
usually means the file is in a repository. But were the *labels* regenerated? Did the
sampling change? Was the set extended? These are separate questions, and the answer to all
three is often not recorded. **Coverage should be measured by whether a past run can be
rebuilt, not by whether a file exists.**

**Why "record everything" is not the same as versioning.** Many teams log requests and
responses and think the problem is solved. That gives *inspectability* -- you can see what
happened -- without *reproducibility* -- you cannot make it happen again. The difference
matters in an investigation that asks a *counterfactual* question, a "what if" question.
"Would this request have succeeded under last week's prompt?" can only be answered by
running it again, and a log cannot do that. Most interesting diagnostic questions are
counterfactual. So logging is a partial substitute that runs out exactly when the
investigation gets hard. It is still worth having. Just do not mistake it for the thing it
looks like.

**Drift is the case where nothing changed and everything did.** {{cite:gama2014}}'s *concept
drift* is when the incoming data shifts while the system stays fixed. Versioning does not
prevent it, but it does make it diagnosable. With everything pinned, a behaviour change with
no artefact change is *evidence*: it points at the data, not the system. A system without
versioning cannot tell drift apart from an unrecorded edit. That is why drift is so often
misdiagnosed.

**{{cite:breck2017}}'s rubric assumes reproducibility.** Almost every test in that checklist
needs you to re-run something and compare. So the rubric depends on this chapter. A team that
cannot reproduce cannot score on most of it. {{cite:paleyes2020deployment}} found that
obstacles appear at every stage, and that is partly a result of this. An unreproducible
pipeline turns every stage's problem into a fresh investigation.

## 8. Implementation

The first listing lists the artefacts that decide behaviour and computes reproducibility as a
product.

```python {tier=A name=eb1}
"""Reproducibility is a product over artefacts, so it fails at the weakest one.

An AI system's behaviour is determined by more things than its code. Change any of them
and the output changes; fail to record any of them and you cannot reproduce what
happened.

Reproducing a past run requires EVERY determining artefact to be pinned, so
reproducibility is a product over coverage -- and a product is dominated by its smallest
term (eq:reproducibility-is-a-product-over-artefacts).

This listing enumerates the artefacts, measures typical coverage, and finds that the
ones teams version well are not the ones that decide the answer.
"""
# (artefact, P(a change to it alters output), P(a team versions it), effort to fix)
ARTEFACTS = [
    ("application code",     0.95, 0.99,  0.0),
    ("model weights",        1.00, 0.92,  1.0),
    ("model version / API",  1.00, 0.58,  1.0),
    ("system prompt",        0.98, 0.34,  2.0),
    ("tool schemas",         0.71, 0.31,  3.0),
    ("retrieval corpus",     0.88, 0.12,  8.0),
    ("retrieval index build", 0.64, 0.09, 5.0),
    ("evaluation set",       0.55, 0.22,  2.0),
    ("decoding parameters",  0.79, 0.47,  1.0),
    ("library versions",     0.42, 0.81,  1.0),
]

print("What determines an AI system's behaviour, and what gets versioned.")
print()
print(f"{'artefact':>24}{'changes output':>17}{'versioned':>12}"
      f"{'uncovered':>12}{'exposure':>11}")
print("-" * 78)
tab = {}
for name, infl, cov, eff in ARTEFACTS:
    unc = infl * (1.0 - cov)
    tab[name] = (infl, cov, unc, eff)
    print(f"{name:>24}{infl:>17.0%}{cov:>12.0%}{1 - cov:>12.0%}{unc:>11.2f}")

print()
print()
print("Reproducibility: the chance that every determining artefact was pinned.")
print("This is a product, so it is dominated by the worst term.")
print()
repro = 1.0
print(f"{'after including':>24}{'this term':>12}{'running product':>18}")
print("-" * 56)
running = []
for name, infl, cov, eff in ARTEFACTS:
    term = cov + (1.0 - cov) * (1.0 - infl)   # pinned, or unpinned but irrelevant
    repro *= term
    running.append((name, term, repro))
    print(f"{name:>24}{term:>12.3f}{repro:>18.4f}")

print()
print(f"probability a past run reproduces exactly: {repro:.2%}")

print()
print()
print("Ranked by exposure -- how much each artefact costs the product.")
print("Exposure is influence times the share not versioned.")
print()
order = sorted(ARTEFACTS, key=lambda a: -(a[1] * (1.0 - a[2])))
print(f"{'rank':>6}{'artefact':>24}{'exposure':>11}{'lifts repro to':>17}"
      f"{'effort':>9}{'per effort':>13}")
print("-" * 82)
gain = {}
for i, (name, infl, cov, eff) in enumerate(order, 1):
    # What reproducibility becomes if this one artefact reaches full coverage.
    r = 1.0
    for n2, i2, c2, e2 in ARTEFACTS:
        c = 1.0 if n2 == name else c2
        r *= c + (1.0 - c) * (1.0 - i2)
    gain[name] = (r, r - repro, (r - repro) / eff if eff > 0 else float("inf"))
    per = f"{(r - repro) / eff:.4f}" if eff > 0 else "free"
    print(f"{i:>6}{name:>24}{infl * (1 - cov):>11.2f}{r:>17.2%}"
          f"{eff:>9.1f}{per:>13}")

print()
print()
print("Building coverage in order of gain per unit of effort.")
print()
by_eff = sorted([a for a in ARTEFACTS if a[2] < 0.999],
                key=lambda a: -gain[a[0]][2])
print(f"{'step':>6}{'artefact fixed':>24}{'effort so far':>15}"
      f"{'reproducibility':>18}")
print("-" * 66)
covered = set()
effort = 0.0
path = []
for name, infl, cov, eff in by_eff:
    covered.add(name)
    effort += eff
    r = 1.0
    for n2, i2, c2, e2 in ARTEFACTS:
        c = 1.0 if n2 in covered else c2
        r *= c + (1.0 - c) * (1.0 - i2)
    path.append((name, effort, r))
    print(f"{len(path):>6}{name:>24}{effort:>15.1f}{r:>18.2%}")

print()
print()
print("The comparison that matters for a plan: what half the effort buys.")
print()
total_effort = effort
half = total_effort / 2.0
reached = [p for p in path if p[1] <= half]
print(f"total effort for full coverage: {total_effort:.1f} units")
print(f"at half that effort ({half:.1f} units): "
      f"{reached[-1][2] if reached else repro:.2%} reproducibility")
print(f"at full effort: {path[-1][2]:.2%}")

print()
print()
print("And what happens if you version everything EXCEPT one thing.")
print()
print(f"{'omitted artefact':>24}{'reproducibility':>18}{'vs full':>12}")
print("-" * 56)
omit = {}
for name, infl, cov, eff in ARTEFACTS:
    r = 1.0
    for n2, i2, c2, e2 in ARTEFACTS:
        c = c2 if n2 == name else 1.0
        r *= c + (1.0 - c) * (1.0 - i2)
    omit[name] = r
    print(f"{name:>24}{r:>18.2%}{r / path[-1][2]:>11.0%}")

print(f"""
The coverage table is the shape of the problem. Application code is versioned
{tab['application code'][1]:.0%} of the time and changes the output
{tab['application code'][0]:.0%} of the time. The retrieval corpus changes the output
{tab['retrieval corpus'][0]:.0%} of the time and is versioned
{tab['retrieval corpus'][1]:.0%} of the time.

**The artefacts teams version well are the ones version control was built for**, and
the ones that most determine an AI system's behaviour are the ones it was not.

The product table is why that matters more than it looks. Reproducing a past run
requires every determining artefact to have been pinned, so the probability is a
product, and it comes out at **{repro:.2%}**
(eq:reproducibility-is-a-product-over-artefacts).

That is not a criticism of any individual practice. Every term in the product is
plausible on its own; four of them are above {0.9:.0%}. **The product of ten
mostly-good numbers is a bad number**, and this is the same arithmetic that produced
ch:ag-loop's chain and ch:inf-distributed's failure domain.

The exposure ranking says where to start. `{order[0][0]}` has exposure
{order[0][1] * (1 - order[0][2]):.2f}, and fixing it alone takes reproducibility from
{repro:.2%} to {gain[order[0][0]][0]:.2%}. `{order[1][0]}` has
{order[1][1] * (1 - order[1][2]):.2f} and reaches {gain[order[1][0]][0]:.2%}.

But exposure is not the right ordering for a plan, because the artefacts differ in what
they cost to fix. Versioning a system prompt is a file in a repository; versioning a
retrieval corpus is a content-addressed snapshot of everything the index was built from,
and the effort column reflects that.

The effort-ordered path is the plan, and it does not have the shape plans usually have.
After {len(reached)} of {len(path)} steps and {reached[-1][1] if reached else 0:.1f} of
{total_effort:.1f} effort units -- half the work -- reproducibility is
{reached[-1][2] if reached else repro:.2%}. Full coverage reaches
{path[-1][2]:.2%}.

**Half the effort buys a tenth of the outcome.** There is no eighty-twenty here, and
there cannot be: a product needs every term, so partial coverage leaves the product
capped by whatever is still missing.

That inverts the usual advice about incremental delivery. For most engineering work,
stopping at eighty percent of the plan captures most of the value. For a product over
artefacts, **stopping early captures almost none of it** -- and a versioning programme
that runs out of political capital at step five has spent
{path[4][1]:.0f} effort units to move reproducibility from {repro:.2%} to
{path[4][2]:.2%}.

The honest framing for a plan is therefore all-or-nothing rather than incremental, which
is an uncomfortable thing to propose and a more accurate one. If the full list cannot be
funded, the right response is to shrink the *system* -- remove an artefact from the
determining set -- rather than to cover a prefix of the list.

The omission table is the one to keep, because it answers the question a team actually
faces: we have versioned nearly everything, is that enough? Omitting
`{min(omit, key=lambda k: omit[k])}` alone leaves reproducibility at
{min(omit.values()):.2%}.

**One unversioned artefact with high influence caps the whole product**, regardless of
how well everything else is covered. That is the practical form of
eq:reproducibility-is-a-product-over-artefacts and the reason a versioning programme
that stops at "the important ones" does not work: the product does not care which ones
you finished.

Two consequences for practice. First, **the list is the deliverable** -- most teams have
never enumerated what determines their system's behaviour, and the enumeration is more
valuable than any individual fix because it reveals the terms nobody was counting.

Second, the corpus and index rows are worth separating from the rest. They are expensive
to version and they have high influence, which makes them the ones a team defers and the
ones that cap the product. ch:sd-storage's derived-copy chain is the same content seen
from the consistency side; here it is seen from the reproducibility side, and both say
the corpus is the artefact nobody is tracking.""")
```

## 9. Practical Example

What decides behaviour, against what gets versioned:

```
                artefact   changes output   versioned   uncovered   exposure
------------------------------------------------------------------------------
        application code              95%         99%          1%       0.01
           model weights             100%         92%          8%       0.08
     model version / API             100%         58%         42%       0.42
           system prompt              98%         34%         66%       0.65
            tool schemas              71%         31%         69%       0.49
        retrieval corpus              88%         12%         88%       0.77
   retrieval index build              64%          9%         91%       0.58
          evaluation set              55%         22%         78%       0.43
     decoding parameters              79%         47%         53%       0.42
        library versions              42%         81%         19%       0.08
```

**The artefacts teams version well are the ones version control was built for.** The
corpus changes the output **88%** of the time and is versioned only **12%** of the time.

The product:

```
         after including   this term   running product
--------------------------------------------------------
        application code       0.991            0.9905
           model weights       0.920            0.9113
     model version / API       0.580            0.5285
           system prompt       0.353            0.1867
            tool schemas       0.510            0.0952
        retrieval corpus       0.226            0.0215
   retrieval index build       0.418            0.0090
          evaluation set       0.571            0.0051
     decoding parameters       0.581            0.0030
        library versions       0.920            0.0027
```

**0.27%** ({{eq:reproducibility-is-a-product-over-artefacts}}). Four of the ten terms are
above 0.9, and the product is under one in three hundred. Each row multiplies the running
total down a little more, like a discount applied again and again.

Building coverage in payback order:

```
  step          artefact fixed  effort so far   reproducibility
------------------------------------------------------------------
     1        application code            0.0             0.28%
     2           system prompt            2.0             0.78%
     3     model version / API            3.0             1.35%
     4     decoding parameters            4.0             2.32%
     5        retrieval corpus           12.0            10.30%
     6          evaluation set           14.0            18.03%
     7            tool schemas           17.0            35.35%
     8   retrieval index build           22.0            84.66%
     9           model weights           23.0            92.02%
    10        library versions           24.0           100.00%
```

**Half the effort buys a tenth of the outcome**
({{eq:partial-coverage-buys-little}}). There is no eighty-twenty in a conjunction. Look at the
last column: it creeps along for most of the list and only jumps near the end.

```mermaid {#fig:product caption="Reproducibility is a conjunction over artefacts, so it is capped by the weakest term and partial coverage buys little. Diagnosability is the logarithm of the same quantity, so every step pays."}
flowchart TD
  A["ten determining artefacts"] --> B["reproducibility<br/>product of coverage<br/>0.27%"]
  A --> C["candidate space<br/>product of values<br/>66,960"]
  B --> D["all-or-nothing<br/>half effort = 10%"]
  C --> E["log of the space<br/>additive per artefact"]
  E --> F["incrementally fundable"]
```

And what leaving out one artefact costs:

```
        omitted artefact   reproducibility     vs full
--------------------------------------------------------
        application code            99.05%        99%
     model version / API            58.00%        58%
           system prompt            35.32%        35%
        retrieval corpus            22.56%        23%
```

**Versioning everything except the corpus leaves reproducibility at 22.56%.** One gap with
high influence caps the product, whatever the rest look like.

The second listing prices what that costs during incidents.

```python {tier=A name=eb2}
"""Un-versioned artefacts are paid for during incidents, at a rate set by search.

The previous listing measured reproducibility as a probability. This one measures what
the missing coverage costs, and the cost is not paid when the artefact changes -- it is
paid weeks later when something is wrong and nobody can say what moved.

Diagnosis is a search over candidate causes. A versioned artefact contributes one known
value; an unversioned one contributes a range that must be explored. So diagnosis time
grows with the size of the candidate space, which grows multiplicatively in the number of
unpinned artefacts (eq:diagnosis-cost-grows-with-unpinned-artefacts).

ch:ops-lifecycle found 15 changes in flight at a 35-day period. This listing shows what
those 15 become when the artefacts underneath them are not pinned.
"""
import math

# (artefact, versioned?, distinct values it could have taken in the window)
ARTEFACTS = [
    ("application code",      True,   14),
    ("model weights",         True,    2),
    ("model version / API",   False,   3),
    ("system prompt",         False,   9),
    ("tool schemas",          False,   4),
    ("retrieval corpus",      False,  31),
    ("retrieval index build", False,   2),
    ("evaluation set",        False,   5),
    ("decoding parameters",   False,   2),
    ("library versions",      True,    6),
]
BISECT_HOURS = 2.6           # cost of testing one hypothesis
INCIDENTS_PER_YEAR = 9.0


def candidates(pinned_set):
    """Size of the space a diagnosis must search."""
    n = 1
    for name, versioned, vals in ARTEFACTS:
        if name in pinned_set or versioned:
            n *= 1          # pinned: exactly one known value
        else:
            n *= vals
    return n


def hours(n_cand):
    """Bisection over an ordered space is log2; unordered is linear in the worst
    case. Real diagnosis is between: assume log2 within an artefact and linear
    across artefacts that must be disambiguated."""
    return BISECT_HOURS * math.log(max(n_cand, 1), 2)


print("Artefacts, and how many distinct values each took during the window a")
print("regression could have been introduced.")
print()
print(f"{'artefact':>24}{'versioned':>12}{'values in window':>19}"
      f"{'contributes':>14}")
print("-" * 72)
for name, versioned, vals in ARTEFACTS:
    print(f"{name:>24}{('yes' if versioned else 'no'):>12}{vals:>19}"
          f"{(1 if versioned else vals):>14}")

base = candidates(set())
print()
print(f"candidate space as-is: {base:,}")
print(f"if everything were pinned: 1")

print()
print()
print("Diagnosis cost, as artefacts are pinned one at a time.")
print()
unpinned = [a for a in ARTEFACTS if not a[1]]
order = sorted(unpinned, key=lambda a: -a[2])
print(f"{'pinned so far':>34}{'candidates':>14}{'diagnosis hrs':>16}"
      f"{'hrs/year':>11}")
print("-" * 78)
pin = set()
path = [(0, "nothing", base, hours(base))]
print(f"{'nothing':>34}{base:>14,}{hours(base):>16.1f}"
      f"{hours(base) * INCIDENTS_PER_YEAR:>11.0f}")
for name, versioned, vals in order:
    pin.add(name)
    c = candidates(pin)
    path.append((len(pin), name, c, hours(c)))
    print(f"{('+ ' + name):>34}{c:>14,}{hours(c):>16.1f}"
          f"{hours(c) * INCIDENTS_PER_YEAR:>11.0f}")

print()
print()
print("What each artefact costs per year, left unpinned.")
print()
print(f"{'artefact':>24}{'values':>9}{'hrs/incident':>15}"
      f"{'hrs/year':>11}{'effort to fix':>16}")
print("-" * 76)
EFFORT = {"model version / API": 1.0, "system prompt": 2.0, "tool schemas": 3.0,
          "retrieval corpus": 8.0, "retrieval index build": 5.0,
          "evaluation set": 2.0, "decoding parameters": 1.0}
cost = {}
for name, versioned, vals in unpinned:
    # Marginal cost: the extra search this artefact alone adds.
    with_it = hours(base)
    without = hours(base / vals)
    cost[name] = (vals, with_it - without,
                  (with_it - without) * INCIDENTS_PER_YEAR, EFFORT[name])
    print(f"{name:>24}{vals:>9}{with_it - without:>15.2f}"
          f"{(with_it - without) * INCIDENTS_PER_YEAR:>11.1f}"
          f"{EFFORT[name]:>16.1f}")

print()
print()
print("Payback: annual hours saved against the effort to pin it.")
print()
rank = sorted(cost, key=lambda k: -(cost[k][2] / cost[k][3]))
print(f"{'rank':>6}{'artefact':>24}{'hrs saved/yr':>15}{'effort':>9}"
      f"{'payback ratio':>16}")
print("-" * 72)
for i, k in enumerate(rank, 1):
    print(f"{i:>6}{k:>24}{cost[k][2]:>15.1f}{cost[k][3]:>9.1f}"
          f"{cost[k][2] / cost[k][3]:>16.1f}")

print()
print()
print("And the interaction with ch:ops-lifecycle's changes-in-flight. A longer")
print("period means more values per artefact, which compounds multiplicatively.")
print()
print(f"{'period days':>13}{'code versions':>16}{'corpus versions':>18}"
      f"{'candidates':>14}{'diagnosis hrs':>16}")
print("-" * 78)
per = {}
for days in (3.0, 7.0, 14.0, 21.0, 35.0):
    code_v = max(1, int(days * 3.0 / 7.0))          # 3 changes a week
    corpus_v = max(1, int(days * 0.9))              # corpus updates daily-ish
    n = 1
    for name, versioned, vals in ARTEFACTS:
        if versioned:
            continue
        if name == "retrieval corpus":
            n *= corpus_v
        else:
            n *= vals
    per[days] = (code_v, corpus_v, n, hours(n))
    print(f"{days:>13.0f}{code_v:>16}{corpus_v:>18}{n:>14,}"
          f"{hours(n):>16.1f}")

print(f"""
The candidate table is the cost of the previous listing's missing coverage, expressed
in the units an incident is measured in. With seven artefacts unpinned and the value
counts shown, a regression could have been introduced by any of **{base:,} distinct
combinations** (eq:diagnosis-cost-grows-with-unpinned-artefacts).

That number is not a search space anyone works through, which is the point. Nobody
enumerates {base:,} hypotheses. What actually happens is that the team
narrows to the two or three they can think of, tries those, and if none is right the
investigation stalls -- so the practical consequence of a large candidate space is not a
long search but an **abandoned** one.

The pinning path prices each step. Pinning `{order[0][0]}` alone takes the space from
{base:,} to {path[1][2]:,} and diagnosis from {path[0][3]:.1f} to {path[1][3]:.1f} hours.
Pinning all seven reaches {path[-1][2]:,} and {path[-1][3]:.1f} hours.

Note the shape, because it is the opposite of the previous listing's. Reproducibility
was a product, and half the effort bought a tenth of the outcome. Diagnosis cost is the
*logarithm* of that product, so **each artefact pinned removes its own log-value from
the total, independently of what else is pinned** -- the reduction is additive rather
than multiplicative.

That difference decides how the work should be justified. If the goal is exact
reproducibility, the programme is all-or-nothing and a half-finished one is nearly
worthless. If the goal is diagnosable incidents, **every step pays its own way**, and
the same list becomes an incrementally-fundable backlog.

Since the second goal is the one that shows up in an incident review, it is usually the
easier case to make -- and it happens to build the same thing.

The per-artefact table ranks by annual cost. `{rank[0]}` is worth
{cost[rank[0]][2]:.1f} hours a year and costs {cost[rank[0]][3]:.1f} to fix, a payback
ratio of {cost[rank[0]][2] / cost[rank[0]][3]:.1f}. `{rank[-1]}` is worth
{cost[rank[-1]][2]:.1f} hours against {cost[rank[-1]][3]:.1f}, a ratio of
{cost[rank[-1]][2] / cost[rank[-1]][3]:.1f}.

**The ranking is not the same as the exposure ranking in the previous listing.** There
the retrieval corpus led because its influence and coverage gap were largest; here the
ordering is driven by value count against effort, and the cheap artefacts with many
versions rise. A team optimising for reproducibility and a team optimising for
diagnosability should build the same things in a different order.

The period table is where this chapter meets ch:ops-lifecycle. The number of distinct
values an artefact took is a function of how long the window is, and the window is the
loop period. At a {3.0:.0f}-day period the candidate space is {per[3.0][2]:,}; at
{35.0:.0f} days it is {per[35.0][2]:,} --
{per[35.0][2] / per[3.0][2]:.0f} times larger.

**The period multiplies the candidate space, and the candidate space is what makes an
incident undiagnosable.** ch:ops-lifecycle argued that a long period destroys
attribution; this table is the mechanism. It is not that fifteen changes are hard to
distinguish. It is that fifteen changes sit on top of thirty-one corpus versions and
nine prompt edits, and the product is what has to be searched.

So the two interventions compose in the direction you would want: shortening the period
reduces the values per artefact, and pinning the artefacts removes them from the product
entirely. Doing both takes the candidate space from {per[35.0][2]:,} to {1} -- there is nothing
to search, because the change that caused it is identified directly.

The practical reading is that **versioning is incident-response tooling that happens to
run continuously.** It is funded as hygiene and it is paid for during outages, which is
why it is chronically under-resourced: the cost lands on a different quarter, a different
metric, and frequently a different team from the one that would have done the work.""")
```

```
                artefact   versioned   values in window   contributes
------------------------------------------------------------------------
        application code         yes                 14             1
     model version / API          no                  3             3
           system prompt          no                  9             9
            tool schemas          no                  4             4
        retrieval corpus          no                 31            31
   retrieval index build          no                  2             2
          evaluation set          no                  5             5
     decoding parameters          no                  2             2
```

**66,960 candidate combinations**
({{eq:diagnosis-cost-grows-with-unpinned-artefacts}}). Nobody searches that many. The team
tries two or three ideas and the investigation stalls.

```
                     pinned so far    candidates   diagnosis hrs   hrs/year
------------------------------------------------------------------------------
                           nothing        66,960            41.7        375
                + retrieval corpus         2,160            28.8        259
                   + system prompt           240            20.6        185
                  + evaluation set            48            14.5        131
                    + tool schemas            12             9.3         84
             + model version / API             4             5.2         47
           + retrieval index build             2             2.6         23
             + decoding parameters             1             0.0          0
```

**Each step pays its own way.** Diagnosis cost is the logarithm of a product, and a logarithm
turns products into sums. So every row in that table cuts the hours by its own fixed amount.

```
  rank                artefact   hrs saved/yr   effort   payback ratio
------------------------------------------------------------------------
     1     model version / API           37.1      1.0            37.1
     2           system prompt           74.2      2.0            37.1
     3          evaluation set           54.3      2.0            27.2
     4     decoding parameters           23.4      1.0            23.4
     5            tool schemas           46.8      3.0            15.6
     6        retrieval corpus          115.9      8.0            14.5
     7   retrieval index build           23.4      5.0             4.7
```

**The retrieval corpus is first by exposure and sixth by payback**
({{eq:reproducibility-and-diagnosability-order-differently}}). The two goals put the same
work in different orders. The corpus saves the most hours, but it also costs the most effort,
so per unit of effort it ranks low.

And the combination with {{ch:ops-lifecycle}}:

```
  period days   code versions   corpus versions    candidates   diagnosis hrs
------------------------------------------------------------------------------
            3               1                 2         4,320            31.4
            7               3                 6        12,960            35.5
           14               6                12        25,920            38.1
           21               9                18        38,880            39.6
           35              15                31        66,960            41.7
```

The period multiplies the candidate space **16×** between 3 and 35 days. But diagnosis
hours rise only **1.3×**, because of the logarithm. **On diagnosis time, the number of
unpinned artefacts matters more than the period.** That tells you which of the two fixes to
do first.

## 10. Production Considerations

Write down the list of artefacts that decide behaviour. Most teams have never done it. The
list is worth more than any single fix, because it brings out terms nobody was counting.

Justify the programme as incident tooling, not as reproducibility. The same backlog is
all-or-nothing under one framing and can be funded step by step under the other. Only one
of those gets funded.

Pin the model version first. It is the cheapest item, it has the highest payback ratio, and
it is the one artefact that changes without anyone on your team doing anything.

Put the system prompt in the repository with the code. It is a string, it is second by
payback, and it is edited by people who are not committing.

Content-address the corpus when you build the index, and record which build served each
request. It is the most expensive item and the one that caps the product. If you put it off,
do so knowingly, not by forgetting.

Measure coverage by whether you can rebuild, not by whether a file exists. "The evaluation set
is in git" and "we can rebuild the evaluation set as it was" are different claims.

Budget the ongoing cost separately from the build cost. Versioning the corpus and the index
is paid on every build. A plan that only counts one-time effort will under-fund exactly the
high-influence items.

Record the set of artefact versions with every served request, not just at deploy time. With
*continuous deployment* (shipping changes many times a day), the snapshot taken at deploy
time is not what served the request you are investigating.

## 11. Common Mistakes

**Assuming code coverage is coverage.** Code is the artefact version control was built for,
and it contributes the smallest term in the product.

**Reading progress as a fraction of the list.** Measure progress by what remains, because
the value is a product.

**Funding the programme on reproducibility.** It is all-or-nothing, and it will end up
half-funded.

**Ranking work by exposure when the goal is diagnosability.** The two orderings differ.

**Treating "the file is in git" as versioned.** The test is whether you can rebuild it.

**Diagnosing drift in an unversioned system.** You cannot tell drift from an unrecorded
edit. So every problem with shifting data looks exactly like a configuration problem.

## 12. Failure Modes

**Abandoned investigation.** The candidate space is so large that the team tries the
obvious ideas, misses, and closes the incident as "unexplained".

**Silent provider model update.** Behaviour changes. Nothing under the team's control
changed. Nothing in the system records that anything happened.

**Half-finished versioning programme.** A lot of effort has been spent, reproducibility is
still near zero, and the sponsor concludes that versioning does not work.

**Corpus reconstruction failure.** A snapshot exists, but its upstream sources have since
been changed. So the snapshot cannot actually be rebuilt. Reproducibility exists on paper
but not in reality.

**Prompt edited in a console.** No commit, no review, no record. The behaviour change shows
up three weeks later as an unexplained metric movement. By then, the person who made it has
forgotten, and nothing in the system remembers.

## 13. Alternatives

**Shrink the set of artefacts that decide behaviour.** Remove artefacts instead of pinning
them: a fixed corpus snapshot per release, a pinned model version, a prompt that truly never
changes. This is cheaper than versioning. It changes the system rather than the tooling,
which is usually the longer-lasting fix. An artefact that cannot vary needs no machinery to
record that it did not.

**Record inputs and outputs instead of artefacts.** Keep the request, the retrieved context
and the response. Then you can *inspect* a past run even if you cannot *re-run* it. This is
much cheaper and good enough for many investigations — until the question becomes a "what
if", which is when investigations get hard. Worth having, but not a substitute.

**Shorten the period instead.** {{ch:ops-lifecycle}}'s fix reduces every value count at
once. It is weaker per unit of effort on diagnosis time, because of the logarithm. But it
also helps the artefacts you have not got round to pinning yet.

**Full deterministic replay.** Pin everything and re-run it. This is what this chapter
describes, done completely. It is correct and expensive. It fits where an unexplained
regression would be very costly.

**Accept unreproducibility and invest in bisection tooling.** This is the
{{ch:ops-lifecycle}} answer applied here. If you cannot shrink the candidate space, make
searching it cheaper.

## 14. Evaluation

Compute and publish the reproducibility product. It is a single number worked out from a
list. A sponsor can understand it, and almost no team has it.

Track the size of the candidate space as a standing metric. It moves with the period and with
coverage, and it predicts how an incident will go.

Measure how often reproduction actually succeeds on a sample of past requests. The product is
an estimate. Trying ten reproductions is a measurement. The two often disagree, and usually
the measurement is worse.

Record the time it takes to find the cause of each incident, and compare it to $c\log_2 N$.
A large gap means the search is not bisecting, and the slower, linear bound applies.

Check coverage claims by trying to rebuild, not by looking for a file.

## 15. Advanced Concepts

The product assumes artefacts change independently, and that assumption is too hopeful.
Artefacts change together. A prompt edit often comes with a tool-schema change. A corpus
refresh often comes with an index rebuild. So the real number of independent unpinned
dimensions is smaller than the count suggests. That makes the candidate space smaller than
{{eq:diagnosis-cost-grows-with-unpinned-artefacts}} implies, and reproducibility higher than
the product implies. It also makes attribution *harder* in a different way. When two
artefacts always change together, pinning one does not tell them apart. You must treat the
pair as a single artefact, with the product of their value counts.

The influence number $\iota_a$ is treated as a constant, but it depends on the rest of the
system. A change to decoding temperature matters hugely for a creative writing task and not
at all for a tightly constrained extraction task. So a single system with several *surfaces*
(different kinds of use) has several different products. The honest approach computes
reproducibility per surface. That is more work and gives a more useful answer. Some surfaces
are already reproducible and some are hopeless, and a single number averages them into
something true of neither.

The effort figures also hide a difference between one-time and ongoing cost. Pinning a
system prompt is a one-time change to where it lives. Pinning a corpus is an ongoing cost,
paid on every index build, in storage and in build time. A plan built on one-time effort
estimates will under-fund the ongoing items, and the ongoing items are mostly the
high-influence ones. **The right unit for this backlog is cost per year, not cost to
build.** The two rank items differently, for the same reason
{{eq:reproducibility-and-diagnosability-order-differently}} does.

There is an unexplored link between versioning and {{ch:sd-architecture}}'s interleaving
result. A pipeline with more *deterministic* stages (stages that always give the same output
for the same input) has more artefacts whose behaviour can be reproduced exactly from their
inputs. So interleaving does not just restore testability — it restores *reproducibility*,
for the same reason. That suggests the number of artefacts that decide behaviour is partly a
design choice, not a fixed fact about the system. A design that gathers the randomness into
fewer stages is easier to version as well as easier to test.

## 16. Connection to Previous Chapters

{{eq:period-destroys-attribution}} from {{ch:ops-lifecycle}} counted changes in flight.
This chapter counts what sits underneath each one. The two multiply into the candidate
space.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} found the corpus's chain
of derived copies expensive for consistency. Here the same chain is expensive for versioning.
Both point at the same neglected artefact.

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} appears again as
{{eq:reproducibility-is-a-product-over-artefacts}}. Seventh instance; same arithmetic.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why the
regression was found late. That is why the window is long, and that is why the candidate
space is large.

## 17. Exercises

1. List the artefacts that decide behaviour for a system you work on. How many are there?
   What is the reproducibility product?

2. Show that $\Pi(S)/\Pi(A)$ depends only on the set that is not yet covered. Explain what
   that means for how you report progress.

3. Compute the candidate space for your own system over a 30-day window. What would it be
   with the two cheapest artefacts pinned?

4. Derive the condition under which the exposure ordering and the payback ordering agree.
   How often does it hold?

5. Model two artefacts that always change together. How does that change both the product
   and the candidate space?

## 18. Interview Questions

1. What would you need to have recorded to reproduce an answer from three weeks ago?

2. We version our code and our model. Roughly what is our reproducibility, and why?

3. Why does a half-finished versioning programme buy almost nothing?

4. Same list of work, two justifications. Why does one get funded and the other not?

5. Our provider updated a model behind a stable name and our metrics moved. What should have
   been in place?

6. We log every request and response. Does that give us reproducibility? What can a log
   answer, and what can it not?

## 19. Research Questions

1. How often do artefacts change together in practice? What does that do to the real
   candidate space?

2. Can reproducibility be measured directly at scale — by re-running a sample of past
   requests — cheaply enough to do it all the time?

3. How much does influence vary from surface to surface? Is a single reproducibility figure
   ever the right summary?

4. Does gathering the randomness into fewer stages measurably improve reproducibility, as
   {{sec:15-advanced-concepts}} suggests?

## 20. Chapter Summary

An AI system's behaviour is decided by artefacts that version control was not built for.
Application code is versioned **99%** of the time. The retrieval corpus is versioned only
**12%** of the time, even though it changes the output **88%** of the time.

Reproducibility is a conjunction — everything must hold at once — so it is a product over
coverage. It comes to **0.27%** across ten artefacts, of which four are covered above 90%
({{eq:reproducibility-is-a-product-over-artefacts}}). Leaving out the corpus alone caps it at
**22.56%**.

That makes the programme all-or-nothing. Half the effort buys **10.30%**, against **100%**
for the complete programme, because the fraction reached depends only on what remains
({{eq:partial-coverage-buys-little}}).

The same list, justified as incident tooling, behaves differently. The candidate space a
diagnosis must search is **66,960** combinations, and diagnosis cost is its logarithm. So
**each artefact pinned removes its own share of the cost, on its own**
({{eq:diagnosis-cost-grows-with-unpinned-artefacts}}), and every step pays.

The two goals put the same work in different orders. The corpus is first by exposure and
**sixth** by payback ({{eq:reproducibility-and-diagnosability-order-differently}}). And the
period multiplies the candidate space **16×** between 3 and 35 days while raising diagnosis
hours only **1.3×**. So the number of unpinned artefacts matters more than the period.

There is a wider lesson in the gap between the two framings, and it is worth taking beyond
versioning. The same body of work had a convex value curve (flat, then a late jump) under one
goal, and a concave one (big early gains, then smaller ones) under another. The work itself
did not change at all. Which curve a project sits on is not a property of the work. It is a
property of what you measure the work against. A team that cannot get a backlog funded has
sometimes picked the wrong goal to measure it by. The remedy is to find the goal under which
the same items pay off step by step.

Carry forward: **write down what determines your system's behaviour**, and **fund the
list as incident tooling, because that framing pays incrementally**.

## 21. Further Reading

- {{cite:sculley2015}} — configuration debt. The unversioned prompt is its purest modern
  example.
- {{cite:breck2017}} — a production-readiness checklist that assumes the reproducibility this
  chapter builds.
- {{cite:paleyes2020deployment}} — obstacles at every stage, partly because pipelines cannot
  be re-run.
- {{cite:gama2014}} — concept drift, which versioning does not prevent but does make
  diagnosable.
