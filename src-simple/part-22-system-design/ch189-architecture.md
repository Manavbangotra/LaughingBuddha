---
id: sd-architecture
number: 189
part: XXII
tier: full
status: draft
requires: [loop-is-not-a-chain, retry-needs-a-verifier, agent-errors-correlate,
           context-is-a-budget]
provides: [three-properties-break-the-stack, semantic-failure-has-no-instrument,
           boundary-decides-testability, model-belongs-interleaved]
citations: [chen2023frugalgpt, hu2024routerbench, cemri2025mast,
            kwon2023pagedattention]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Name the three properties that make a language model different from every component
  normal system design was built around. Say which classical techniques each property
  breaks.
- Show why availability monitoring does not just give too rosy a picture of a
  model-backed system. It measures a different quantity entirely. (*Availability* is
  the share of requests that get a well-formed response at all.)
- Work out how far a *semantic error rate* — the share of answers that are wrong in
  meaning — overruns an availability error budget that cannot see it.
- Find the boundary between stages of a request that ordinary code handles and stages
  a model handles. You will rank stages by how much coverage each one buys per unit of
  cost.
- Explain why a single boundary is the wrong shape. The stages worth giving to a model
  do not sit next to each other in a row. You will see what *interleaving* (mixing
  code and model stages) buys that a single boundary cannot.

## 2. Why This Matters

Everything in this book so far has been about making a model do something useful.
This part is about what happens when you have to keep it running for real users.

Those are different problems. The gap between them is not about size. The central
component of a normal production system has three properties:

- It is **deterministic**: the same input always gives the same output.
- It is **cheap relative to the request**: calling it is not the biggest cost.
- It is **either working or not**: when it fails, you can see the failure.

Thirty years of reliability engineering assumes all three. A language model has none
of them.

Each property on its own has been seen before. Engineers know nondeterminism (the same
input giving different outputs) from *distributed systems* — software spread over many
machines. They know expense from anything with a cloud bill. What nobody has seen
before is the third: a component that **succeeds and is wrong**. It returns `200 OK`
(the web's "all fine" signal) along with a confident wrong answer. That turns out to
be the property that does the most damage.

{{sec:9-practical-example}} measures how much of seven classical techniques survives
all three properties together. Nothing survives above **36%**. The technique that
survives worst — at **5%** — is health checks
({{eq:three-properties-break-the-stack}}). A *health check* is a regular automatic
"are you alive?" test. It is the very instrument an operations team would name first
if you asked what tells them the system is healthy.

This is not a problem you can fix by tuning settings. It tells you which parts of a
normal design have to be **replaced, not adjusted**. That list is the plan for the
rest of this part.

## 3. Prerequisites

You need the result from {{ch:ag-loop}} that a loop is not a chain
({{eq:loop-is-not-a-chain}}). It says that the reliability of each step multiplies
together, which is why long pipelines fail. This chapter shows the same multiplication
turning up in an architecture diagram instead of an agent trace.

You need the finding from {{ch:ag-recovery}} that a retry needs a verifier
({{eq:retry-needs-a-verifier}}). A *verifier* is something that can tell a right
answer from a wrong one. This chapter re-derives that rule as a constraint on
architecture, not on agents. That is a stronger claim, because it applies to systems
with no agent in them at all.

Two more ideas come back here as concerns about capacity and cost. One is the result
from {{ch:as-failures}} that agent errors correlate — they tend to happen together
({{eq:agent-errors-correlate}}). The other is the treatment of context as a budget in
{{ch:mcp-schemas}} ({{eq:context-is-a-budget}}).

It helps to know about error budgets and availability targets, but you do not need
to. {{sec:6-mathematical-foundation}} defines everything it uses.

## 4. Intuitive Explanation

Imagine someone hands you a component and asks you to build a reliable service around
it. You ask three questions. The answers decide your whole design.

*Does the same input give the same output?* If yes, you can cache: store the answer
and reuse it. You can write a test that checks for one exact output and run it
forever. You can retry a failure and know the retry repeats the same attempt.

If no, all three of those go away. A cache may serve an answer that was right for a
different context. A *golden test* — one that compares against a single stored
"correct" output — fails on a correct answer that is just worded differently. And a
retry is a **fresh sample**, a new roll of the dice, not a second try at the same
calculation.

*Is one call expensive compared with the whole request?* If no, you plan capacity by
counting requests. You balance load by treating all requests as interchangeable.

If yes, things change. A request that costs forty times another is no longer
interchangeable with it. Capacity planning stops depending on traffic alone. And here
is the sharp part: the cost of a **wasted** call becomes about as large as the cost of
a useful one. Retrying gets expensive exactly when you need it most.

*Can you see when it fails?* This is the one people get wrong. Normal components fail
by not answering. They time out, return error 500, or refuse the connection. Every
instrument in the software stack is built around that shape of failure.

A model fails by answering **incorrectly**. It replies with a 200 "OK" status, in
neat, well-formed JSON, in a tone of total confidence. There is nothing for a health
check to catch. There is nothing for a *circuit breaker* (a switch that cuts off a
failing component) to trip on. Nothing in your availability dashboard moves.

That last point is worth saying plainly, because it is the most important idea in this
part. **Your availability graph can read 99.9% while a third of your users are getting
wrong answers.** The graph is not lying. It is answering a question you stopped caring
about the moment you put a model in the path. In plain words: it is like a restaurant
proudly reporting that every plate left the kitchen, without checking whether the food
was what the customer ordered.

## 5. Formal Explanation

Now let us write this down precisely.

Let a system be a pipeline of stages $s_1, \ldots, s_n$. Each stage is handled either
by deterministic code or by a model call. Write $T$ for the set of classical
reliability techniques: caching, retry, golden-output testing, health checking,
capacity planning, circuit breaking, and load balancing. For each $t \in T$, let
$v(t) \in [0,1]$ be the share of its normal value that survives when you apply it to a
stage handled by a model. A value of 1 means it works fully; 0 means it is useless.

Each technique rests on an assumption. Each of the three properties attacks some of
those assumptions. If you treat the attacks as independent, and each one multiplies
the technique's value down, you get

$$ v(t) \;=\; d_{\text{nondet}}(t)\cdot d_{\text{cost}}(t)\cdot d_{\text{wrong}}(t) $$ (eq:three-properties-break-the-stack)

Here each $d(t) \in [0,1]$ is the share that survives that one property. The fact
that this is a product is the important part. A technique needs to survive **all
three** properties to stay useful. Suppose a technique is fine against two properties
but wiped out by the third. It is not two-thirds useful. Multiply anything by zero and
you get zero. It is broken.

The second structure is about *observability* — whether you can see what is going on.
Let $a$ be the normal availability of the service: the probability that a well-formed
response comes back. Let $e$ be the **semantic error rate**: the probability that a
response that does come back is wrong. Your instrument reports $a$. The user actually
experiences $a(1-e)$ — the chance of getting a response *and* it being right. The gap

$$ \Delta \;=\; a - a(1-e) \;=\; a\,e $$ (eq:semantic-failure-has-no-instrument)

is invisible to every availability measurement. It grows with $e$, not with anything
the monitoring stack looks at. This is the formal meaning of "a component that
succeeds and is wrong has no instrument."

The third structure is the design decision. Take a pipeline of $n$ stages. For each
stage $i$:

- $c_i \in [0,1]$ is the share of inputs at that stage that deterministic code handles
  correctly.
- $\kappa_i^{m}$ and $\kappa_i^{c}$ are the costs of the model and the code at that
  stage.
- $w_i$ is the share of the system's testable surface that the stage represents — how
  much of what you can test lives there.

For a design $D$ that names which stages the model handles,

$$ \text{cov}(D) = \prod_{i \notin D} c_i \prod_{i \in D} \mu, \qquad \text{test}(D) = \sum_{i \notin D} w_i $$ (eq:boundary-decides-testability)

where $\mu$ is the coverage of a model stage (the share of inputs a model handles
correctly). Coverage is a **product**. That is {{eq:loop-is-not-a-chain}} again: six
stages that each handle most inputs combine into a system that handles very few. In
plain words: if each of six checkpoints lets through most people, the share who get
through all six can still be tiny.

## 6. Mathematical Foundation

The error-budget consequence of {{eq:semantic-failure-has-no-instrument}} deserves its
own section. It turns an abstract gap into a number an operations team already
manages.

An availability target $a$ implies an *error budget* $B = 1 - a$. This is the share of
requests that are allowed to fail. A 99.9% target gives $B = 0.001$ — one failure in
a thousand. The true failure rate of a model-backed service, once you count semantic
failure, is

$$ \varepsilon \;=\; 1 - a(1-e) $$

The ratio $\varepsilon / B$ is how many times the real failure rate overruns the
budget. The budget $B$ is small and $e$ is not, so this ratio is driven mostly by
$e / B$. The overspend grows **in a straight line with the semantic error rate divided
by a budget a thousand times smaller** (three orders of magnitude). That is why the
numbers in {{sec:9-practical-example}} are so large. A 6% semantic error rate against
a 0.1% budget is not a 6% problem. It is a **61 times** problem. In plain words: if
your allowance is one bad answer per thousand and you give sixty, you have blown your
allowance about sixty times over.

Now the optimisation. Start from {{eq:boundary-decides-testability}}. Giving stage $i$
to the model gains $(\mu - c_i)$ in coverage. It costs an extra
$(\kappa_i^{m} - \kappa_i^{c})$, and you lose $w_i$ of testable surface. Ranking stages
by

$$ r_i \;=\; \frac{\mu - c_i}{\kappa_i^{m} - \kappa_i^{c}} $$ (eq:model-belongs-interleaved)

gives the order in which stages should be handed over to the model. Here is the key
observation: **nothing in $r_i$ depends on $i$'s position in the pipeline.** The
ranking is free to jump around — to interleave. {{sec:9-practical-example}} finds that
it does. So the familiar question "where do we draw the boundary?" expects an answer
where all model stages sit together in one block. The real answer does not look like
that.

## 7. Internal Mechanics

Why does each technique break the way it does? The mechanism matters, because it tells
you what the replacement has to look like.

**Caching** assumes the same input deserves the same answer. Under nondeterminism this
assumption gets weaker but does not vanish. The answer is not identical, but it is
usually acceptable. That is why caching survives at 19% rather than 0%. What breaks is
the *guarantee*, not the usefulness. So the replacement is a cache with a **semantic
staleness policy** — a rule for when a stored answer no longer fits — rather than no
cache at all. {{ch:sd-routing-caching}} builds one.

**Retry** assumes failures are *transient*: brief glitches that go away on their own.
With a model, a retry is a fresh sample from a distribution of possible answers. So
retrying a wrong answer is not a second attempt at the same calculation. It is a new
draw that may be wrong in a new way. Retry only survives if something can tell right
from wrong, which is exactly {{eq:retry-needs-a-verifier}}. Expense makes it worse:
retries cost real money. The failure taxonomy (a sorted list of failure types) in
{{cite:cemri2025mast}} shows retries are often spent on failures that no number of
retries would fix.

**Golden-output tests** assume the output is a fixed function of the input. This is
the technique that nondeterminism destroys most directly. It survives at only 15%
under nondeterminism alone. That is why the regression test suite you would reach for
first is the one you cannot use. (A *regression test* checks that a change did not
break something that used to work.)

**Health checks** assume a component is simply up or down. A model that is up returns
wrong answers with the same status code as right ones. That is why health checks
survive at only **5%**, the worst in the table. No version of a health check can catch
semantic failure, because a health check, by its design, only asks whether the
component responds.

**Capacity planning** assumes every request costs about the same. When one request
costs forty times another, capacity depends on the **mix** of requests, not the count.
And the mix shifts with how users behave. The work on memory management for outputs
of varying length in {{cite:kwon2023pagedattention}} is the same problem seen from the
serving layer.

**Circuit breakers** assume errors can be seen. They have the same flaw as health
checks, one layer up. A breaker cannot trip on an error rate it cannot see.

**Load balancing** assumes requests are equivalent. It survives best, at 36%, because
balancing something is better than balancing nothing. But when costs vary widely, it
turns into a queueing problem rather than a simple sharing-out problem. {{ch:sd-async}}
takes that up.

The pattern across all seven: the techniques that survive best are those whose
assumption is *weakened* by the three properties. The ones that survive worst are
those whose assumption is *negated* — flatly contradicted.

## 8. Implementation

The listing below encodes the seven techniques, their assumptions, and how much each
property degrades them. Then it measures what survives.

```python {tier=A name=bu1}
"""Three properties conventional architecture does not assume together.

A production system's central component is usually deterministic, cheap relative
to the request, and either working or not. A language model is none of those:

  nondeterministic   the same input can produce different output
  expensive          one call can cost more than the rest of the request
  occasionally wrong it returns 200 OK and the wrong answer

Each individually has precedent. Together they break specific classical
techniques, and this listing measures which ones and how badly
(eq:three-properties-break-the-stack).

The technique that breaks worst is the one nobody notices: a 200 response
containing a wrong answer is invisible to every availability instrument built in
the last thirty years.
"""
M = 200000

# (technique, what it assumes, degradation under each property)
# Degradation is the share of the technique's normal value that survives.
TECHNIQUES = [
    ("response caching",     "same input, same answer", 0.35, 1.00, 0.55),
    ("retry on failure",     "failures are transient",  0.90, 0.40, 0.25),
    ("golden-output tests",  "output is a function",    0.15, 1.00, 0.60),
    ("health checks",        "up or down",              0.95, 1.00, 0.05),
    ("capacity planning",    "cost per request is flat", 0.80, 0.20, 0.90),
    ("circuit breakers",     "errors are observable",   0.95, 0.85, 0.15),
    ("load balancing",       "requests are equivalent", 0.85, 0.45, 0.95),
]
PROPS = ["nondeterministic", "expensive", "sometimes wrong"]


def surviving(t):
    """Share of a technique's classical value that survives all three."""
    return t[2] * t[3] * t[4]


print("Classical techniques, and how much of each survives a component that is")
print("nondeterministic, expensive, and occasionally wrong.")
print()
print(f"{'technique':>22}{'assumes':>28}" + "".join(f"{p[:9]:>11}"
                                                    for p in PROPS)
      + f"{'survives':>11}")
print("-" * 106)
tab = {}
for t in TECHNIQUES:
    tab[t[0]] = surviving(t)
    print(f"{t[0]:>22}{t[1]:>28}{t[2]:>11.0%}{t[3]:>11.0%}{t[4]:>11.0%}"
          f"{surviving(t):>11.0%}")

print()
print()
print("Ranked by what is left, which says which parts of a conventional design")
print("have to be replaced rather than tuned.")
print()
order = sorted(tab, key=lambda k: tab[k])
look = {t[0]: t for t in TECHNIQUES}
print(f"{'rank':>6}{'technique':>22}{'survives':>11}{'broken by':>28}")
print("-" * 68)
for i, name in enumerate(order, 1):
    t = look[name]
    worst = PROPS[min(range(3), key=lambda k: t[2 + k])]
    print(f"{i:>6}{name:>22}{tab[name]:>11.0%}{worst:>28}")

print()
print()
print("Which property does the most damage, summed across techniques.")
print()
print(f"{'property':>22}{'mean survival':>16}{'techniques it halves':>23}")
print("-" * 61)
dmg = {}
for k, p in enumerate(PROPS):
    vals = [t[2 + k] for t in TECHNIQUES]
    halved = sum(1 for v in vals if v < 0.5)
    dmg[p] = (sum(vals) / len(vals), halved)
    print(f"{p:>22}{sum(vals) / len(vals):>16.0%}{halved:>23}")

print()
print()
print("The one that matters most is the one with no instrument. Availability")
print("monitoring sees a 200 response; semantic failure is inside it.")
print()
P_UP = 0.999
print(f"{'semantic error rate':>21}{'availability sees':>19}"
      f"{'users experience':>19}{'gap':>10}")
print("-" * 69)
sem = {}
for e in (0.02, 0.06, 0.15, 0.30):
    seen = P_UP
    real = P_UP * (1 - e)
    sem[e] = (seen, real, seen - real)
    print(f"{e:>21.0%}{seen:>19.3%}{real:>19.3%}{seen - real:>10.1%}")

print()
print()
print("And what that does to an error budget. A 99.9% availability target with")
print("a semantic error rate the target cannot see:")
print()
print(f"{'semantic error rate':>21}{'budget nominal':>16}{'budget real':>14}"
      f"{'overspend':>12}")
print("-" * 63)
BUDGET = 1 - P_UP
for e in (0.02, 0.06, 0.15, 0.30):
    real_err = 1 - P_UP * (1 - e)
    print(f"{e:>21.0%}{BUDGET:>16.3%}{real_err:>14.3%}"
          f"{real_err / BUDGET:>12.0f}x")

print(f"""
The survival column is what a conventional design looks like after the central
component acquires three unusual properties. Nothing in the table survives above
{max(tab.values()):.0%}, and the technique that survives worst is the one an
operations team would name first if asked what tells them the system is healthy.

**Health checks survive {tab['health checks']:.0%}**
(eq:three-properties-break-the-stack). A health check answers "is it up", and a
model that is up
returns a confident wrong answer with the same status code as a right one.

The property doing the most damage is the third, and not by the count. Expense
halves as many techniques as sometimes-wrong does -- {dmg['expensive'][1]} each --
but it leaves a mean survival of {dmg['expensive'][0]:.0%} against
sometimes-wrong's {dmg['sometimes wrong'][0]:.0%}. Expense degrades broadly;
being wrong destroys.

That is worth separating from the other two because the industry has vocabulary
for them and not for it. Nondeterminism is familiar from distributed systems.
Expense is familiar from anything with a cloud bill. **A component that succeeds
and is wrong has no established instrument at all**, and the last two tables are
why that matters.

At a {0.06:.0%} semantic error rate, availability monitoring reports
{sem[0.06][0]:.3%} and users experience {sem[0.06][1]:.3%}. The instrument is not
slightly optimistic; it is measuring a different quantity.

The error-budget table converts that into the unit teams actually manage. A
{0.999:.1%} availability target has a budget of {BUDGET:.3%}. At a
{0.06:.0%} semantic error rate the real failure rate is {1 - P_UP * 0.94:.3%} --
**an overspend of {(1 - P_UP * 0.94) / BUDGET:.0f} times the entire budget**,
against an instrument reporting the budget as nearly untouched.

So the architectural consequence is narrow and load-bearing: **a system with a
model in it needs a second reliability instrument**, measuring whether answers are
right rather than whether responses arrived. Nothing in a conventional stack
supplies one, every chapter of this part assumes one exists, and it is the first
thing to build.

The rest of the ranking says what else has to be replaced rather than tuned.
Golden-output tests survive {tab['golden-output tests']:.0%}, which is why
ch:sd-architecture cannot recommend the usual regression suite. Retries survive
{tab['retry on failure']:.0%} -- ch:ag-recovery's finding, arriving as an
architecture constraint rather than an agent one. And caching survives
{tab['response caching']:.0%}, which ch:sd-routing-caching takes up in detail.

Load balancing survives best at {tab['load balancing']:.0%}, and even that is
degraded: requests are no longer equivalent when one costs forty times another,
which is a queueing problem ch:sd-async has to solve.""")
```

## 9. Practical Example

The survival table shows what a normal design looks like once its central component
gains three unusual properties.

```
             technique                     assumes  nondeterm  expensive  sometimes   survives
----------------------------------------------------------------------------------------------------------
      response caching     same input, same answer        35%       100%        55%        19%
      retry on failure      failures are transient        90%        40%        25%         9%
   golden-output tests        output is a function        15%       100%        60%         9%
         health checks                  up or down        95%       100%         5%         5%
     capacity planning    cost per request is flat        80%        20%        90%        14%
      circuit breakers       errors are observable        95%        85%        15%        12%
        load balancing     requests are equivalent        85%        45%        95%        36%
```

Nothing survives above **36%**. Ranked from worst to best, the order tells you which
parts of a normal design have to be replaced rather than tuned:

- health checks (**5%**),
- golden-output tests and retry (**9%** each),
- circuit breakers (**12%**),
- capacity planning (**14%**),
- caching (**19%**),
- load balancing (**36%**).

Which property does the most damage? You cannot answer that just by counting:

```
              property   mean survival   techniques it halves
-------------------------------------------------------------
      nondeterministic             71%                      2
             expensive             70%                      3
       sometimes wrong             49%                      3
```

Expense cuts as many techniques in half as being sometimes-wrong does — three each.
But expense leaves an average survival of **70%**, while sometimes-wrong leaves only
**49%**. **Expense degrades broadly; being wrong destroys.** In plain words: expense is
like a light rain on everything, while being wrong is a flood in a few places.

And being wrong destroys because nothing measures it:

```
  semantic error rate  budget nominal   budget real   overspend
---------------------------------------------------------------
                   2%          0.100%        2.098%          21x
                   6%          0.100%        6.094%          61x
                  15%          0.100%       15.085%         151x
                  30%          0.100%       30.070%         301x
```

A 99.9% availability target comes with a budget of **0.100%**. At a 6% semantic error
rate, the real failure rate is **6.094%**. That is an overspend of **61 times** the
entire budget — while the instrument reports the budget as nearly untouched. At a 30%
error rate the overspend is **301 times**.

The consequence for architecture is narrow but everything rests on it: **a system with
a model in it needs a second reliability instrument.** This instrument measures
whether answers are right, not whether responses arrived. Nothing in a normal stack
supplies one. Every later chapter of this part assumes one exists. It is the first
thing to build.

The second listing asks the design question that follows. Model stages lose these
techniques; deterministic stages keep them. So how deep into a request should the
model reach?

```python {tier=A name=bu2}
"""Where to put the boundary between the deterministic system and the model.

Every stage of a request can be done by code or by a model. Code is testable,
cheap and deterministic; a model handles inputs nobody enumerated. So the
architecture question is not WHETHER to use a model but HOW DEEP to let it reach
(eq:boundary-decides-testability).

This is ch:ag-what-is-an-agent's router-versus-agent decision and ch:as-graph's
graph-versus-loop decision, restated at the level of a whole system. The new part
is what it does to the properties the first listing said were broken: a
deterministic stage keeps caching, retries, golden tests and health checks
working, and a model stage does not.
"""
# A request pipeline. Each stage can be code or model.
# (stage, share of requests where code alone suffices, cost of a model call,
#  cost of the code path, share of the request's value it carries)
STAGES = [
    ("parse the request",     0.94, 1.0, 0.02, 0.10),
    ("classify intent",       0.71, 1.0, 0.02, 0.15),
    ("gather context",        0.88, 1.4, 0.05, 0.15),
    ("decide what to do",     0.34, 2.2, 0.02, 0.30),
    ("compose the answer",    0.12, 3.0, 0.02, 0.25),
    ("format and validate",   0.97, 0.8, 0.01, 0.05),
]
N = len(STAGES)


def design(depth):
    """`depth` is how many stages, counting from the last, the model handles.
    depth=0 is pure code; depth=N is model all the way in.

    Returns (coverage, cost, testable share).
    """
    cov = 1.0
    cost = 0.0
    testable = 0.0
    for i, (name, code_ok, m_cost, c_cost, weight) in enumerate(STAGES):
        if i >= N - depth:
            cost += m_cost
            cov *= 0.985            # a model stage handles nearly anything
        else:
            cost += c_cost
            cov *= code_ok          # code fails on what it did not anticipate
            testable += weight
    return cov, cost, testable


print("A six-stage request pipeline. Each stage is handled by code or by the")
print("model; the boundary is how deep the model reaches.")
print()
print(f"{'stage':>22}{'code suffices':>15}{'model cost':>12}{'code cost':>11}"
      f"{'weight':>9}")
print("-" * 69)
for name, ok, mc, cc, w in STAGES:
    print(f"{name:>22}{ok:>15.0%}{mc:>12.1f}{cc:>11.2f}{w:>9.0%}")

print()
print()
print("Every boundary position.")
print()
print(f"{'model handles':>28}{'coverage':>11}{'cost':>8}{'testable':>11}")
print("-" * 58)
tab = {}
for d in range(N + 1):
    cov, cost, testable = design(d)
    tab[d] = (cov, cost, testable)
    label = ("nothing (pure code)" if d == 0 else
             "everything" if d == N else "the last %d stages" % d)
    print(f"{label:>28}{cov:>11.1%}{cost:>8.2f}{testable:>11.0%}")

print()
print()
print("What each additional stage of model reach buys and costs.")
print()
print(f"{'model handles':>16}{'coverage gain':>15}{'cost added':>12}"
      f"{'testable lost':>15}")
print("-" * 58)
mg = {}
for d in range(1, N + 1):
    dc = tab[d][0] - tab[d - 1][0]
    dk = tab[d][1] - tab[d - 1][1]
    dt = tab[d - 1][2] - tab[d][2]
    mg[d] = (dc, dk, dt)
    print(f"{d:>16}{dc:>+15.1%}{dk:>+12.2f}{dt:>+15.0%}")

print()
print()
print("Per stage, ignoring position: how much coverage a model buys there, and")
print("what it costs.")
print()
print(f"{'stage':>22}{'code suffices':>15}{'coverage bought':>17}"
      f"{'cost':>8}{'per cost':>11}")
print("-" * 73)
per = {}
for name, ok, mc, cc, w in STAGES:
    gain = 0.985 - ok
    cost = mc - cc
    per[name] = gain / cost
    print(f"{name:>22}{ok:>15.0%}{gain:>+17.1%}{cost:>8.2f}"
          f"{gain / cost:>11.3f}")

print()
print()
print("Ranked, against the intuition that a model belongs everywhere or nowhere.")
print()
order = sorted(per, key=lambda k: -per[k])
look = {s[0]: s for s in STAGES}
print(f"{'rank':>6}{'stage':>22}{'per cost':>11}{'code suffices':>15}")
print("-" * 54)
for i, name in enumerate(order, 1):
    print(f"{i:>6}{name:>22}{per[name]:>11.3f}{look[name][1]:>15.0%}")

print()
print()
print("And the property this part turns on: what share of the system keeps")
print("caching, retries, golden tests and health checks working.")
print()
print(f"{'model handles':>28}{'coverage':>11}{'testable':>11}"
      f"{'classical techniques':>22}")
print("-" * 72)
for d in (0, 2, 3, 6):
    cov, cost, testable = tab[d]
    label = ("nothing" if d == 0 else "everything" if d == N
             else "the last %d stages" % d)
    verdict = ("all work" if testable > 0.9 else
               "most work" if testable > 0.6 else
               "few work" if testable > 0.2 else "none work")
    print(f"{label:>28}{cov:>11.1%}{testable:>11.0%}{verdict:>22}")

print(f"""
The boundary table is the trade in one place. Pure code covers
{tab[0][0]:.1%} of requests at a cost of {tab[0][1]:.2f} and keeps
{tab[0][2]:.0%} of the system testable. Model-all-the-way covers
{tab[6][0]:.1%} at {tab[6][1]:.2f} and keeps {tab[6][2]:.0%}.

**The boundary decides how much of the system retains the properties
ch:sd-architecture's first listing said were broken**
(eq:boundary-decides-testability) -- caching, retries, golden tests and health
checks all work on a deterministic stage and none of them work on a model stage.

That is the same structure as ch:as-graph's graph-versus-loop and
ch:ag-what-is-an-agent's router-versus-agent, and it lands in the same place: the
extremes are both wrong, and the interesting question is where in between.

But the per-stage table says something the boundary framing cannot express, and it
is the more useful finding.

Ranked by coverage bought per unit of cost, the model earns its place at
`{order[0]}` ({per[order[0]]:.3f}), `{order[1]}` ({per[order[1]]:.3f}) and
`{order[2]}` ({per[order[2]]:.3f}). It does not earn its place at
`{order[-1]}` ({per[order[-1]]:.3f}) or `{order[-2]}` ({per[order[-2]]:.3f}) --
roughly a factor of fifteen between the best and worst stages.

Now look at where those stages sit. Classify is the SECOND stage; parse and gather
are first and third. **The stages where a model earns its place are not
contiguous**, so there is no depth at which a single boundary captures them.

Which means the boundary framing -- the model handles everything from stage k
onward -- is the wrong shape. The right design **interleaves**: deterministic
parsing, model classification, deterministic retrieval, model decision, model
composition, deterministic validation.

That has a practical consequence worth stating plainly. Each deterministic stage
between model stages is a place where the classical techniques come back:
you can cache the retrieval, unit-test the parser, health-check the validator, and
retry the deterministic parts safely. **Interleaving does not merely cost less
than model-everywhere; it restores testability in the gaps**, and the gaps are
where the operational instruments live.

The last table prices the extremes honestly. Pure code covers
{tab[0][0]:.1%} of requests, which is not a viable product -- six stages at
{0.94:.0%} to {0.12:.0%} multiply badly, and that multiplication is
ch:ag-loop's chain arriving in an architecture diagram. Model-everywhere covers
{tab[6][0]:.1%} and leaves nothing testable.

The design that puts the model at the three stages that earn it covers most of the
gap and keeps the other three stages instrumented -- which is the recommendation,
and it is neither of the two positions the debate is usually conducted between.""")
```

Moving the boundary step by step across a six-stage pipeline gives:

```
               model handles   coverage   testable  classical techniques
------------------------------------------------------------------------
                     nothing       2.3%       100%              all work
           the last 2 stages      19.4%        70%             most work
           the last 3 stages      56.1%        40%              few work
                  everything      91.3%         0%             none work
```

Pure code covers only **2.3%** of requests. That is six stages multiplying together —
{{eq:loop-is-not-a-chain}} showing up in an architecture diagram. But everything stays
testable. Putting the model everywhere covers **91.3%** and keeps nothing testable.

Now rank the stages by coverage bought per unit of cost
({{eq:model-belongs-interleaved}}). This says something the boundary idea cannot
express:

```
  rank                 stage   per cost  code suffices
------------------------------------------------------
     1     decide what to do      0.296            34%
     2    compose the answer      0.290            12%
     3       classify intent      0.281            71%
     4        gather context      0.078            88%
     5     parse the request      0.046            94%
     6   format and validate      0.019            97%
```

The top three stages beat the bottom three by a factor of roughly four. The best beats
the worst by about **fifteen**. Now look at where they sit in the pipeline. `classify
intent` is the **second** stage. But `parse the request` and `gather context` — the
first and third — are in the bottom half. **The stages where a model earns its place
are not next to each other.** So no single boundary depth can capture them.

The right design **interleaves**: deterministic parsing, then model classification,
then deterministic retrieval, then model decision, then model composition, then
deterministic validation.

```mermaid {#fig:interleaved caption="The stages worth giving to a model are not contiguous, so the deterministic stages survive as gaps between them, and each gap restores the classical techniques."}
flowchart LR
  A["parse<br/>code"] --> B["classify<br/>model"]
  B --> C["gather context<br/>code"]
  C --> D["decide<br/>model"]
  D --> E["compose<br/>model"]
  E --> F["validate<br/>code"]
  A -.- A1["testable, cacheable"]
  C -.- C1["testable, cacheable"]
  F -.- F1["testable, cacheable"]
```

This has a consequence worth saying plainly. Each deterministic stage between model
stages is a place where the classical techniques **come back**. You can cache the
retrieval. You can unit-test the parser. You can health-check the validator. You can
safely retry the deterministic parts. So interleaving does more than cost less than
putting the model everywhere. **It restores testability in the gaps**, and the gaps
are where your operational instruments live.

## 10. Production Considerations

The second instrument is the first thing to build, and it is not optional. In practice
it takes one of three forms:

- a sampled stream of answers that humans review;
- an automated verifier that checks a subset of requests;
- a *proxy signal* that tends to move with semantic failure — for example, users
  retrying, thumbs-down rates, or people escalating to a human channel.

All three are worse than an availability graph at what they do. All three are
infinitely better than nothing.

Instrument the **gaps**, not just the ends. In the interleaved design, the
deterministic stages are the only places where normal observability means what it
says. So that is where to put assertions (checks in the code), cache-hit metrics, and
health checks. A trace that records only the model calls throws away the part of the
system you can actually reason about.

Cost per request is a distribution, not a single number. Set budgets and alerts on
*percentiles* (for example, the cost that 95 out of 100 requests stay under). An
average cost that looks fine can hide a *tail*: a small share of requests that eats
most of the spending. And that tail moves with user behaviour, not with traffic.

One note about people, because it decides whether any of this survives contact with a
real team. The availability graph has an owner, a dashboard, a paging policy (who gets
woken up at night), and usually a quarterly review. The semantic error rate usually
has none of those on the day you first measure it. So it gets worse quietly, while the
instrument that *does* have an owner keeps showing green. Give the second instrument
the same weight in the organisation as the first. That means a named owner, a target,
and a place in the same review. Otherwise it becomes a graph nobody reads.

A related point about rollout. The two instruments measure different quantities. So a
deploy can improve one and make the other worse, and the usual canary logic will not
catch it. (A *canary* is a new version released to a small slice of traffic first, as
a test.) A canary that watches latency and error rate will happily promote a build
that answers faster and more wrongly. Canaries for model-backed systems need the
semantic signal in the promotion gate — the check that decides whether the new version
goes out to everyone. That in turn means the signal must be fast enough to gate on.
This is a real constraint on how you build the second instrument. Design for it before
the first bad deploy, not after.

Expect the boundary to move. As models get cheaper, $r_i$ rises for every stage, and
more stages cross the threshold to the model. As a field's deterministic tooling
improves, $c_i$ rises and stages cross back to code. Recompute the ranking every
quarter, not just once.

## 11. Common Mistakes

**Reading the availability graph as a health signal.** It is a real measurement — of a
question that is no longer the important one. The overspend table shows what it is
hiding.

**Drawing a single boundary because the diagram looks neater.** The ranking
interleaves. A single block boundary either gives the model stages it has not earned,
or holds back stages it has earned.

**Retrying a semantic failure.** Without a verifier, a retry is a fresh sample. It
costs money and may be wrong in a new way ({{eq:retry-needs-a-verifier}}).

**Planning capacity on request count.** When costs differ by forty to one, capacity
depends on the mix of requests.

**Treating the three properties as one problem.** They break different techniques and
need different replacements. The useful part of the survival table is the column for
each property, not the total.

## 12. Failure Modes

**Silent semantic drift.** A change to the model or the prompt shifts the error rate,
and no instrument moves. Only the second instrument detects it. That is why lacking
one is a failure mode, not just a gap.

**Cache poisoning by context mismatch.** A cached answer that was correct in one
context is served in another. This gets worse as the cache hit rate rises — so it
worsens exactly when the cache starts to pay off.

**Retry storms under semantic failure.** A failure that retries cannot fix keeps using
up budget until a cost ceiling stops it. Here the expensive property amplifies the
sometimes-wrong one.

**Capacity exhaustion driven by the tail.** The mix of requests shifts toward expensive
stages. Capacity runs out while traffic stays the same. Every dashboard that counts
requests reports this as normal.

**Boundary creep.** Stages move to the model one at a time. Each move makes sense on
its own. In the end nothing deterministic remains between model stages, and the
testable gaps are gone.

## 13. Alternatives

**Deterministic only.** Covers 2.3% in the listing's pipeline. This works only where
you can genuinely list every possible input, which is rarer than it looks.

**Model only.** Covers 91.3% and keeps nothing testable. Reasonable for prototypes and
for systems where failures are cheap. Not reasonable once someone is on call.

**Cascade routing.** Instead of fixing which stages use a model, send each request to
a cheap or an expensive model depending on how hard it is. {{cite:chen2023frugalgpt}}
reports matching the best single model with up to 98% cost reduction, or +4% accuracy
at the same cost. But a cascade only works if something judges when the cheap answer
is good enough. That is the verifier problem again, now wearing a cost hat.
{{cite:hu2024routerbench}} made the trade-off something you can measure rather than
just claim, with over 405,000 precomputed inference outcomes. {{ch:sd-routing-caching}}
takes this up. It works together with interleaving rather than replacing it.

**A human in the loop at every model stage.** This brings back an instrument, but it
slows *throughput* (how many requests you handle per second). It makes sense where
each error is costly. The autonomy analysis in {{ch:aise-autonomy}} applies directly.

## 14. Evaluation

Measure the **semantic** error rate, not just availability. If you cannot automate it,
sample answers and review them. Report it next to availability, never instead of it.
They are different quantities, and showing the pair is the whole point.

Track the **overspend ratio** $\varepsilon / B$ explicitly. It turns a semantic error
rate into the unit the on-call team already manages. It is also the number that
persuades budget owners to pay for the second instrument.

For the boundary, measure $c_i$ for each stage — the share of inputs deterministic
code handles correctly. Measure it on real traffic, not estimates. Everything in
{{eq:model-belongs-interleaved}} follows from $c_i$, and it is the parameter people
most often guess.

Track **testable share** as a main architectural metric. Suppose a design improves
coverage while pushing testable share to zero. It has swapped a property you can
measure for one you cannot. Nothing in a normal dashboard will tell you so.

## 15. Advanced Concepts

The independence assumption in {{eq:three-properties-break-the-stack}} is a
simplification. In reality the properties interact. Expense raises the cost of being
sometimes wrong: a wrong answer wastes an expensive call *and* needs another one.
Nondeterminism amplifies both. A more faithful model would use a *super-multiplicative*
form, where the combined damage is worse than the plain product. The order of the
ranking would stay the same, but the survival figures are too hopeful.

The coverage model treats $\mu$ as the same for every stage. That understates the case
for interleaving. In reality, a model stage with deterministic stages on both sides
sees a **narrower range of inputs** than one buried in a chain of model stages. So its
real coverage is higher. Interleaving improves the model stages as well as keeping the
deterministic ones.

There is also a question the cost model in {{eq:model-belongs-interleaved}} skips. It
prices a stage by the cost of the call. But the cost that matters in operation is the
cost of the call *plus the expected cost of being wrong at that stage*. These two are
not proportional. A wrong intent classification is cheap to detect and cheap to
recover from, because the next deterministic stage sees an intent it cannot serve. A
wrong composition is expensive to detect, and it lands straight in front of the user.
If you weight each stage by how recoverable its failures are — rather than by the
price of its call — the ranking changes. In general it moves the model toward stages
whose errors a later deterministic stage can catch. This is the same imbalance
{{ch:ag-termination}} used to decide when to stop. Here it shows up as a decision
about placement instead of stopping.

{{eq:agent-errors-correlate}} matters for how stages combine. If consecutive model
stages fail together rather than independently, the product in
{{eq:boundary-decides-testability}} is too hopeful for designs with many model stages.
Then a deterministic stage between two model stages does more than bring back
techniques. It **breaks the correlation**, because it *re-grounds* the input — resets
it to checked, known facts before the next model sees it.

## 16. Connection to Previous Chapters

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} appears here as the coverage product:
six stages ranging from 94% down to 12% combine to 2.3%. The result is the same. The
setting is a request pipeline instead of an agent trace, and that is what makes it a
constraint on architecture.

{{eq:retry-needs-a-verifier}} from {{ch:ag-recovery}} is re-derived here from the
survival table, at 9%. It arrives independently, from a model of classical techniques
rather than of agents. That makes the claim stronger.

{{eq:context-is-a-budget}} from {{ch:mcp-schemas}} becomes the spread in costs that
breaks capacity planning and load balancing.

The failure taxonomy in {{cite:cemri2025mast}} gives the real-world shape of the
failures the second instrument has to catch.

## 17. Exercises

1. Recompute the survival table with a super-multiplicative interaction between
   *expensive* and *sometimes wrong*. Does the ranking change, or only the values?

2. Take a service you work on. Estimate $c_i$ for each stage from real traffic. Rank
   the stages by {{eq:model-belongs-interleaved}}. Do the model stages end up in one
   block?

3. Work out the semantic error rate at which the overspend ratio reaches 100, for a
   99.95% availability target. Compare it with the 99.9% case.

4. Change the second listing so that a model stage with deterministic stages on both
   sides has a higher $\mu$ than one that follows another model stage. How far does
   that push the best design toward interleaving?

5. Design a second instrument for a system you know. State its sampling rate and its
   cost. State the smallest change in semantic error rate it could detect within a
   week.

## 18. Interview Questions

1. Your availability dashboard reads 99.95% and users complain the answers are wrong.
   What is the dashboard measuring, and what would you build?

2. Why is retrying a model call different from retrying a database call?

3. A colleague proposes: "let the model handle everything from intent classification
   onward." What is wrong with the *shape* of that proposal, no matter where the
   boundary sits?

4. How does a wide spread in request costs change load balancing? What does it turn
   load balancing into?

5. Which survives better under the three properties — caching or health checks? Why
   is the answer surprising?

## 19. Research Questions

1. Can you estimate the semantic error rate live, without a verifier, from proxy
   signals alone? Can you do it precisely enough to run an error budget on it?

2. Is there a principled way to choose $\mu$ for each stage from the *entropy* (the
   unpredictability) of its input distribution, instead of assuming it is constant?

3. How much of the correlation between consecutive model failures does a deterministic
   stage between them really break? The claim in {{sec:15-advanced-concepts}} is
   plausible but nobody has measured it.

4. Does the interleaving result still hold when you combine it with routing
   ({{cite:chen2023frugalgpt}})? Or do cascades change the ranking of the stages?

## 20. Chapter Summary

A language model is nondeterministic, expensive, and occasionally wrong. Normal system
design assumes none of those. If you model the damage as independent effects that
multiply together ({{eq:three-properties-break-the-stack}}), no technique survives
above **36%**, and health checks survive at only **5%**.

Being wrong does the most damage. This is not about how many techniques it hits —
expense cuts as many in half. It is about how deep the damage goes: **49%** average
survival against expense's **70%**. Expense degrades broadly; being wrong destroys.
That is because it is the only one of the three with no instrument
({{eq:semantic-failure-has-no-instrument}}). A 6% semantic error rate overspends a
99.9% availability budget by **61 times**, while the dashboard reads 99.900%.

The design response is a boundary between stages handled by code and stages handled
by a model ({{eq:boundary-decides-testability}}). Sweeping the boundary gives the
familiar extremes: **2.3%** coverage with everything testable, or **91.3%** coverage
with nothing testable.

But ranking stages by coverage per unit of cost ({{eq:model-belongs-interleaved}})
shows that the stages worth giving to a model are **not next to each other**. `classify
intent` ranks third, while the stages around it rank fourth and fifth. So the right
design interleaves. Interleaving brings back the classical techniques in the
deterministic gaps; it does not merely cost less.

Two things to carry forward: **build the second instrument first**, and **instrument
the gaps**.

## 21. Further Reading

- {{cite:chen2023frugalgpt}} — cascade routing, and the cost argument for a judge.
- {{cite:hu2024routerbench}} — 405,000+ precomputed outcomes, which make the trade-off
  between cost and quality measurable.
- {{cite:cemri2025mast}} — the real-world failure taxonomy behind the second
  instrument.
- {{cite:kwon2023pagedattention}} — memory management when outputs vary in length; the
  spread in costs seen at the serving layer.
