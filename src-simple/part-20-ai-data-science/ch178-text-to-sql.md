---
id: aids-text-to-sql
number: 178
part: XX
tier: full
status: draft
requires: [gradeable-is-not-representative, check-strong-build-weak,
           errors-are-the-interface, decision-cost-versus-dilution]
provides: [grounding-not-syntax, meaning-lives-outside-the-schema,
           execution-is-not-correctness, silent-failure-dominates,
           free-check-before-paid-check]
citations: [yu2018spider, li2023bird, huang2024dacode, testini2025dsautomation,
            greshake2023indirect]
---


## 1. Learning Objectives

By the end of this chapter you will be able to:

- Break text-to-SQL into its four sub-problems, and say which one the accuracy gap
  comes from. (*Text-to-SQL* means turning a question in plain English into a
  database query written in SQL.)
- Explain why a human analyst's $92.96\%$ score says nothing about how well they
  write SQL.
- Tell *execution accuracy* apart from correctness, and say why you cannot measure
  the difference once a system is live.
- Say which kinds of failure announce themselves and which stay hidden.
- Put the available checks in order of how many extra errors each catches per second
  spent — including the one check that costs nothing.

## 2. Why This Matters

Of all the stages in {{ch:aids-stack}}'s stack, text-to-SQL is the best measured. That
makes it the right place to see what a benchmark number does say, and what it does
not.

{{cite:yu2018spider}} turned it into a test of *generalisation* — whether a system can
handle things it has never seen. Their benchmark has $10{,}181$ questions over
$200$ databases with many tables each, covering $138$ subject areas. It is split so
that both the queries *and the database layouts (schemas)* in the test set are new
to the system. {{cite:li2023bird}} then made it realistic: $95$ databases, $33.4$ GB
of data, $37$ professional fields. They reported **$40.08\%$ execution accuracy
against $92.96\%$ for humans.** Execution accuracy means: run the query, and see if it
gives the right answer.

A gap of fifty-three points tempts you to think that writing SQL is hard.
{{sec:9-practical-example}} breaks the task into parts and finds something else. On a
clean benchmark schema, building the SQL is the biggest source of failure, at
$41.9\%$. On a realistic database it is only $5.7\%$. There, three *grounding*
problems cause $94.2\%$ of failures. Grounding means tying the words in the question
to the actual data: which tables and columns to use, what the cells really contain,
and what the business words mean.

The "what if" test settles it. Make SQL building perfect, and you gain $+0.4$ points.
Make grounding perfect, and you gain $+47.8$ ({{eq:grounding-not-syntax}}). **The hard
part of text-to-SQL is not SQL.**

That changes how you should read the human score. A person scoring $92.96\%$ is not
better at writing queries. They have worked at the company for two years, and they
know that `status = 3` means cancelled
({{eq:meaning-lives-outside-the-schema}}).

The second half of the chapter asks what a live system can do about this. It finds a
worse problem. Execution accuracy compares your query with a correct reference query.
A live system does not have one. Using only what the system can actually see,
**$61.4\%$ of wrong queries run without errors and return rows**
({{eq:silent-failure-dominates}}). That is no accident. A grounding error *is* a
perfectly well-formed query — it just asks about the wrong thing.

## 3. Prerequisites

You need {{eq:check-strong-build-weak}} and the gradeability argument from
{{ch:aids-stack}}. This chapter looks at the most gradeable activity in the stack, and
finds that even here the score does not mean what it seems to.

You need {{eq:error-message-as-selector}} from {{ch:ag-tool-calling}}. It says a good
error message helps the model pick the right fix. A database error is that kind of
message — and most database errors are bad at it.

You need {{eq:decision-cost-versus-dilution}} from {{ch:mcp-primitives}}. What you put
in the prompt (the schema, sample values, documentation) is the same question of a
limited context budget, in a new setting. Adding more helps the model decide, but
also waters down its attention.

You should already know SQL and how relational tables and schemas work.

## 4. Intuitive Explanation

Someone asks: *how many active enterprise customers did we add in Q3?*

To answer in SQL you need four different things. Only one of them is SQL.

**Which tables and columns.** Is it `customers`, or `accounts`, or both joined
through `organisations`? Does "added" mean the `created_at` on the account, or the
`activated_on` on the subscription? A benchmark schema with twelve well-named tables
makes this easy. A real company data warehouse with four hundred tables, six of them
named something like `customer`, does not.

**What the values are.** "Enterprise" is a pricing tier. Is it stored as
`'enterprise'`, `'ENTERPRISE'`, `'ent'`, or `tier_id = 3`? Nothing in the schema
tells you. You have to look. And looking at every distinct value in four hundred
tables will not fit in a prompt.

**What the words mean here.** "Active" might mean the customer has a current
subscription. Or that they logged in within thirty days. Or that they are not marked
as churned (left). The company has its own definition, which may or may not be
written down somewhere. "Q3" depends on when the company's financial year starts.

**The SQL itself.** A join, a date range, a count, maybe a subquery.

Models are good at the fourth part. {{sec:9-practical-example}} puts SQL building at
$86\%$ on realistic databases and $88\%$ on clean ones. That is barely different,
because the query language does not get harder when the database gets messier.

Everything else falls apart. Getting the values right drops from $97\%$ to $62\%$.
And because you need all four parts right at once, their success rates multiply. So
the overall score collapses. Think of a four-link chain: if each link holds most of
the time, the chain as a whole still breaks often.

That is why the human score is so high. The analyst is not better at SQL. They know
the tier codes. They know what "active" means here. They know that the `customers`
table was retired eighteen months ago, and everyone uses `dim_customer` now. **The
meaning lives outside the schema**, and they carry it in their head.

Now the problem in real use, which is worse than the benchmark problem.

A benchmark grades by *execution accuracy*. It runs the generated query, runs the
reference query, and compares the results. In real use there is no reference query.
If you had one, you would just have run it.

So the system must judge whether its answer is right from what it can see. And
{{sec:9-practical-example}} finds that most wrong answers look exactly like right
ones. A grounding error produces a valid query on the wrong column. It runs without
complaint and returns a believable number.

$61.4\%$ of failures look like that. The user asks a question, gets a table back,
and the table is wrong.

There is a ladder of checks you can climb, and one rung on it is free. Once the query
has run, you already have the results in hand. Yet nobody looks at whether they are
empty. Checking that catches twenty-one points of wrong queries at no extra cost.
Many live systems skip it, because "the query ran" is where their success path ends.

## 5. Formal Explanation

**Breaking the task down.** A correct answer needs all four sub-problems solved. Let
their success probabilities be $s_1..s_4$, which depend on what kind of database you
have. Then overall accuracy is their product:

$$A = \prod_{i=1}^{4} s_i$$

Write $s_i^{c}$ for success rates on a clean benchmark and $s_i^{r}$ for realistic
ones. If you lift sub-problem $j$ up to its clean rate, you gain:

$$\Delta_j = \Big(\prod_{i \ne j} s_i^{r}\Big)\big(s_j^{c} - s_j^{r}\big)$$ (eq:grounding-not-syntax)

This grows with the *gap* $s_j^c - s_j^r$, not with the level. SQL building has a gap
of $s^c - s^r = 0.02$. Value grounding has a gap of $0.35$. **A sub-problem that is
already reliable adds nothing to the gap, however central it looks.**

**Why the gap sits where it does.** A schema is a description of form: table names,
column names, types and keys. But to answer a question you also need two more things.
You need the *extension* — which values actually appear in the data. And you need the
*intension* — what the organisation means by its words. Neither is in the schema:

$$I_{\text{needed}} = I_{\text{schema}} \cup I_{\text{values}} \cup I_{\text{convention}}$$ (eq:meaning-lives-outside-the-schema)

In words: the information you need is the schema, plus the values, plus the
company's conventions. A benchmark database is built so that $I_{\text{schema}}$ is
nearly enough on its own. A real company database is not. The missing part is what
an experienced analyst brings.

**Execution accuracy versus correctness.** A benchmark computes:

$$\text{EA} = \Pr\big[R(q_{\text{gen}}) = R(q_{\text{ref}})\big]$$

That is, the chance that the result of the generated query matches the result of the
reference query. This needs $q_{\text{ref}}$. In real use, all you can see is
$R(q_{\text{gen}})$ and some facts about it. So sort the possible outcomes by what you
can see:

$$\Omega = \{\text{syntax}, \text{runtime}, \text{empty}, \text{plausible-wrong}, \text{correct}\}$$

The first three announce themselves: a syntax error, a crash while running, or an
empty result. The last two look exactly the same unless you have a reference:

$$\Pr[\text{correct} \mid \text{ran and returned rows}] = \frac{\pi_c}{\pi_c + \pi_{pw}}$$ (eq:execution-is-not-correctness)

In plain words: if a query ran and returned rows, the chance it is right is the share
of correct answers among all answers that look fine.

**The silent case dominates because of how the task breaks down.** A grounding error
gives a valid query over columns that exist. So it very likely lands in
`plausible-wrong`. A SQL-building error gives broken or type-mismatched SQL, so it
crashes:

$$\Pr[\text{plausible-wrong} \mid \text{grounding}] \gg \Pr[\text{plausible-wrong} \mid \text{construction}]$$ (eq:silent-failure-dominates)

Put this together with {{eq:grounding-not-syntax}}. The kind of failure that dominates
on realistic databases is the kind you cannot see. These are one fact, not two.

**The check ladder.** A check $k$ catches a given way of failing $p$ with power
$\kappa_{kp}$, at a cost of $c_k$. Rank the checks by how much extra each catches per
unit of extra cost:

$$\rho_k = \frac{\sum_p \pi_p (\kappa_{kp} - \kappa_{k-1,p})}{c_k - c_{k-1}}$$ (eq:free-check-before-paid-check)

For the empty-result check, $c_k - c_{k-1} = 0$, because the query has already run.
So $\rho \to \infty$: you get something for nothing. **A check whose input you already
have should always be done.** It is the only rung on the ladder where you never need
to weigh it up.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Gaps, not levels, decide where to invest.** In {{eq:grounding-not-syntax}}, $\Delta_j$
is proportional to $s_j^c - s_j^r$. That is why this reasoning is wrong: "the model
is only $86\%$ at SQL building, so we should improve that." It is $86\%$ on both kinds
of database. So it explains none of the difference between them.

**The invisible failure mode is built in, not a side effect.** From
{{eq:silent-failure-dominates}}, the move toward grounding failures on realistic
databases *is* a move toward silent failures. They are the same events seen two ways.
So suppose a system gets better at realistic data but does not change how it checks
its answers. Its visible error rate will fall, and its true error rate will fall less.

**A free check goes first.** In {{eq:free-check-before-paid-check}}, a cost of
$\Delta c = 0$ makes the empty-result check always worth doing. There is no threshold
and no trade-off. When such checks are missing, that tells you where someone drew the
line for "success", not anything about cost.

## 7. Internal Mechanics

### 7.1 The four sub-problems, and what fixes each

The diagram shows the four sub-problems and the extra inputs that help each one.

```mermaid {#fig:sql-subproblems caption="The four sub-problems of text-to-SQL. Only the last is about SQL, and only the last is nearly solved."}
flowchart TD
    Q[natural language question] --> SL["schema linking<br/>which tables, which columns"]
    SL --> VG["value grounding<br/>what do the cells contain"]
    VG --> EK["external knowledge<br/>what do the terms mean here"]
    EK --> SC["SQL construction<br/>joins, aggregation, windows"]
    SC --> R[query]
    D1[(column descriptions)] -.-> SL
    D2[(value dictionaries,<br/>sampled cells)] -.-> VG
    D3[(metric definitions,<br/>business glossary)] -.-> EK
```

The dotted inputs are the fixes that matter. None of them is work on the model.
Column descriptions, a list of the distinct values for low-cardinality columns
(columns with only a few possible values), a written definition of what the company
means by "active" — these are all **documentation**. {{sec:9-practical-example}}
values them at $+47.8$ points, against $+0.4$ for a better SQL generator.

### 7.2 Sampled values are the highest-return prompt content

The single most effective fix for grounding is also the most mechanical. Put real
sample values for the relevant columns into the prompt.

A schema line saying `tier VARCHAR(32)` tells the model nothing about whether to
write `'enterprise'` or `'ENT'`. A line saying `tier VARCHAR(32) -- e.g. 'ENT',
'PRO', 'FREE'` settles it. For low-cardinality columns, the full list of values fits.
For high-cardinality ones (with many possible values), a handful of examples shows
the format.

This uses up some of the context budget, so it falls under the trade-off from
{{ch:mcp-primitives}}. Sampled values are content loaded in advance. They water down
the prompt, and they go out of date when the data changes. The rule from that chapter
about how often something changes (its *volatility*) applies. A `status` list of
codes is stable, so it belongs in the prompt. A list of current customer names is
not stable, so it does not.

### 7.3 Schema linking at scale is a retrieval problem

*Schema linking* is the step of picking which tables and columns a question is about.
A real warehouse has more tables than fit in a context window. So schema linking
becomes exactly the problem from {{ch:mcp-schemas}}: fetch the relevant subset, and
show only that.

The same results apply. Showing fewer tables, each well described, beats showing more
tables with short descriptions. And the thing to measure becomes *retrieval recall*:
how often the right table is among those fetched. When the right table is not
fetched, the model writes a confident query against a believable wrong table. That
lands in the silent-failure bucket.

**So schema retrieval recall feeds straight into the silent error rate.** You can
measure it using questions where you already know the correct tables.

### 7.4 Database errors as selectors

{{ch:ag-tool-calling}} found that error messages are the cheapest way to make a
system more reliable. Database engines are a natural experiment in getting this
wrong.

`ERROR: column "customer_tier" does not exist` is a good error. It names the missing
thing. Some engines add `HINT: Perhaps you meant "customer_tier_id"`, which is close
to ideal, because it names the likely alternative.

`ERROR: syntax error at or near ")"` is not a good error. Nor is a silent empty
result, which is what you get when you filter on a value that does not exist.

The practical lesson: **wrap the database's errors before passing them back to the
model.** Add the schema information that the engine has but leaves out. For example,
the columns that do exist on the table mentioned, or the distinct values present in
a filtered column that matched nothing. That turns an unhelpful failure into the
helpful kind described in {{eq:error-message-as-selector}}. It is server-side work,
the kind {{ch:mcp-building}} argued gives the most benefit for the effort.

### 7.5 The empty result is the most under-used signal

An empty result is not an error, but it is very often a symptom of one.
{{sec:9-practical-example}} links $37\%$ of value-grounding failures to it. The query
filtered on `tier = 'enterprise'`, but the column contains `'ENT'`.

Treating an empty result as suspicious costs nothing, since the query has already run.
And it turns a silent failure into a visible one, for a large share of exactly the
kind of error that dominates. The right response is not to throw an error but to
*investigate*. Report the empty result together with the distinct values that really
are in the filtered columns. That both explains the failure and gives the retry the
grounding it needs.

### 7.6 Aggregate reconciliation, the best paid check

*Aggregate reconciliation* means checking a result against a total you already know.
{{sec:9-practical-example}} finds that doing this automatically catches $+16.6$
points of errors in $3.3$ seconds. A human reading the SQL catches $+8.6$ in $85.5$
seconds. So reconciliation catches roughly twice as much at one twenty-fifth of the
cost.

The idea is simple and worth building directly. Given a result, compute one separate
quantity that should agree with something you already know. For example: a total row
count against a known table size, a sum against a published figure, or this period's
number against last period's. If they disagree by more than some tolerance, that is a
strong sign the query counted the wrong group of things.

It works because it checks a *property of the answer*, not a property of the query.
Grounding errors change which things are counted, while leaving the query well
formed. This is the nearest thing text-to-SQL has to the runnable verifier of
{{ch:as-specialized}}. It is also why this activity scores as well as it does,
compared with the ungradeable middle of {{ch:aids-stack}}'s pipeline.

### 7.7 Showing the query is not the same as review

{{sec:9-practical-example}} says a human reading the SQL gives poor value per second.
Yet this chapter still recommends showing the user the query. That is not a
contradiction.

The human-read row in the listing prices *systematic review*: a person checking every
single query. That is expensive. And {{ch:ag-termination}}'s finding on *habituation*
(people stop paying attention to things they see over and over) says it gets worse
with volume — and a query interface produces a lot of volume.

Showing the query is different. It costs nothing, and it does not block anything. It
makes the error *findable* by the one person who knows what the question meant. Not
on every query, but on the one where the number looks surprising. That is the
"advise rather than gate" idea from {{ch:as-roles}}: something offered as advice
always gives some benefit, while a forced review can fade to none.

It also has a second effect that the listing does not model. A user who sees
`WHERE tier = 'enterprise'`, and knows the codes are three letters long, can correct
the system's grounding for good. That is the only mechanism here that actually adds to
$I_{\text{convention}}$, rather than working around the fact that it is missing.

### 7.8 The semantic layer is the structural answer

{{sec:13-alternatives}} lists a *semantic layer* as one option. It deserves more than a
line. It is the only fix in this chapter that changes the problem itself, rather than
working around it.

{{eq:meaning-lives-outside-the-schema}} splits the information you need into schema,
values and convention. It says the last two are missing from what the model sees.
Every fix so far — sampled values, column descriptions, glossaries of metrics — gives
that information *to the prompt*. That means giving it again on every query. It means
keeping it fresh while the database changes. And it means paying the context cost
described in {{ch:mcp-schemas}} every time.

A semantic layer gives it *to the schema* instead. Metrics are defined once, as
objects. `active_customers` becomes a definition, not a filter that someone works out
again each time. The model then queries those definitions rather than the raw tables.
Convention stops being outside information. It becomes part of what the query
language can say.

That closes the two biggest sub-problem gaps at once. Value grounding mostly goes
away, because the semantic layer's dimensions have declared sets of values, instead
of whatever the underlying column happens to hold. Outside knowledge mostly goes away
too, because the definition *is* the knowledge, written down and kept under version
control. What is left is schema linking over a much smaller set of better-named
objects — plus SQL building, which was never the problem.

The cost is real, and it is why this is not advice for everyone. Someone has to build
the layer and maintain it. That is the same documentation work that
{{sec:10-production-considerations}} recommends, done once in a form a computer can
run, instead of again and again in a prompt. Some organisations already have one: a
metrics store, a well-kept dbt project, or a BI semantic model. (dbt and BI tools are
common software for organising business data.) Those organisations are in a much
better position for text-to-SQL than their raw warehouse suggests. They often do not
realise this is the asset that matters.

Here is the general point, which comes back in {{ch:aids-agentic-eda}}: **when the
missing information is convention, the lasting fix is to write the convention down
somewhere a computer can run it**, not to get better at guessing it.

## 8. Implementation

There are two listings. The first breaks the accuracy gap into its parts. The second
asks what a live system can actually see.

```python {tier=A name=grounding-not-syntax}
"""Why realistic text-to-SQL scores 40% when the SQL is not the hard part.

cite:yu2018spider made text-to-SQL a generalisation problem: 10,181 questions over
200 multi-table databases in 138 domains, split so that both the queries and the
SCHEMAS in the test set are unseen. cite:li2023bird then made it a realistic one:
95 databases, 33.4 GB, 37 professional domains -- and reported 40.08% execution
accuracy against 92.96% for humans.

A 53-point gap invites the assumption that generating SQL is hard. This listing
decomposes the task into its four sub-problems and asks which one the gap is in
(eq:grounding-not-syntax):

  schema linking     which tables and columns does this question refer to
  value grounding    what do the cells actually contain -- 'CA', 'Calif.', 'California'
  external knowledge facts not in the schema: what counts as 'active', a fiscal year
  SQL construction   joins, aggregation, subqueries, window functions
"""
import numpy as np

rng = np.random.default_rng(4507)

M = 60000

# (name, success on a clean benchmark schema, success on a realistic database)
SUBPROBLEMS = [
    ("schema linking",     0.93, 0.71),
    ("value grounding",    0.97, 0.62),
    ("external knowledge", 0.95, 0.68),
    ("SQL construction",   0.88, 0.86),
]


def run(profile, m=M, subs=None):
    """profile 0 = clean benchmark, 1 = realistic database."""
    subs = subs or SUBPROBLEMS
    ok = np.ones(m, dtype=bool)
    blame = np.full(m, -1, dtype=np.int64)
    for i, row in enumerate(subs):
        p = row[1 + profile]
        good = rng.random(m) < p
        newly = ok & ~good
        blame[newly] = i
        ok &= good
    return float(ok.mean()), blame


print("Four sub-problems, each with a success rate on a clean benchmark schema")
print("and on a realistic production database.")
print()
print(f"{'sub-problem':>20}{'clean':>9}{'realistic':>12}{'drop':>9}")
print("-" * 50)
for name, a, b in SUBPROBLEMS:
    print(f"{name:>20}{a:>9.0%}{b:>12.0%}{b - a:>+9.0%}")

print()
print()
print("End-to-end, and where the failures come from.")
print()
tot = {}
for profile, label in ((0, "clean benchmark"), (1, "realistic database")):
    acc, blame = run(profile)
    tot[label] = (acc, blame)
    print(f"{label:>22}: {acc:.1%} end-to-end")
print()
print(f"{'first failure at':>20}{'clean':>10}{'realistic':>12}")
print("-" * 42)
share = {}
for i, (name, _, _) in enumerate(SUBPROBLEMS):
    a = float((tot['clean benchmark'][1] == i).mean())
    b = float((tot['realistic database'][1] == i).mean())
    share[name] = (a, b)
    print(f"{name:>20}{a:>10.1%}{b:>12.1%}")

print()
print()
print("As a share of the FAILURES, which is the view that says what to work on.")
print()
print(f"{'first failure at':>20}{'clean':>10}{'realistic':>12}")
print("-" * 42)
fs = {}
for name in share:
    a_tot = 1 - tot['clean benchmark'][0]
    b_tot = 1 - tot['realistic database'][0]
    fs[name] = (share[name][0] / a_tot, share[name][1] / b_tot)
    print(f"{name:>20}{fs[name][0]:>10.1%}{fs[name][1]:>12.1%}")

print()
print()
print("The counterfactual that matters for where to spend effort: fix ONE")
print("sub-problem to its clean-benchmark level, leave the rest realistic.")
print()
base = tot['realistic database'][0]
print(f"{'lifted to clean level':>22}{'end-to-end':>13}{'gain':>9}")
print("-" * 45)
cf = {}
for i, (name, a, b) in enumerate(SUBPROBLEMS):
    subs = [list(r) for r in SUBPROBLEMS]
    subs[i][2] = subs[i][1]
    v = run(1, subs=[tuple(r) for r in subs])[0]
    cf[name] = (v, v - base)
    print(f"{name:>22}{v:>13.1%}{v - base:>+9.1%}")

print()
print()
print("And the grounding group together -- schema linking, value grounding and")
print("external knowledge -- against SQL construction alone.")
print()
grounding = [list(r) for r in SUBPROBLEMS]
for i in range(3):
    grounding[i][2] = grounding[i][1]
g_only = run(1, subs=[tuple(r) for r in grounding])[0]
sqlonly = [list(r) for r in SUBPROBLEMS]
sqlonly[3][2] = sqlonly[3][1]
s_only = run(1, subs=[tuple(r) for r in sqlonly])[0]
print(f"{'realistic, as is':>34}{base:>10.1%}")
print(f"{'SQL construction made perfect':>34}{s_only:>10.1%}"
      f"  ({s_only - base:+.1%})")
print(f"{'grounding made perfect':>34}{g_only:>10.1%}"
      f"  ({g_only - base:+.1%})")

print()
print()
print("How the gap moves with database realism -- interpolating each")
print("sub-problem between its clean and realistic rates.")
print()
print(f"{'realism':>9}{'schema':>9}{'values':>9}{'knowledge':>12}{'SQL':>7}"
      f"{'end-to-end':>13}")
print("-" * 59)
rl = {}
for t in (0.0, 0.33, 0.66, 1.0):
    subs = [(n, a, a + (b - a) * t) for n, a, b in SUBPROBLEMS]
    v = run(1, subs=subs)[0]
    rl[t] = (v, [s[2] for s in subs])
    print(f"{t:>9.0%}" + "".join(f"{s[2]:>{w}.0%}" for s, w in
                                 zip(subs, (9, 9, 12, 7)))
          + f"{v:>13.1%}")

print(f"""
The failure-share table is the chapter in two columns.

On a clean benchmark schema, SQL construction is the largest single source of
failure at {fs['SQL construction'][0]:.1%}. On a realistic database it is
{fs['SQL construction'][1]:.1%}, and the three grounding problems together are
{fs['schema linking'][1] + fs['value grounding'][1] + fs['external knowledge'][1]:.1%}.

The counterfactual makes it decisive. Lifting SQL construction to its
clean-benchmark level is worth {cf['SQL construction'][1]:+.1%}. Lifting the
grounding group is worth {g_only - base:+.1%}, from {base:.1%} to {g_only:.1%}.

**The hard part of text-to-SQL is not SQL** (eq:grounding-not-syntax). Generating
correct SQL from a correct understanding is close to solved; working out what the
question refers to in a database nobody documented is not.

That is worth sitting with, because it reframes what cite:li2023bird's
40.08%-against-92.96% actually reports. It is not a measurement of a model's
command of a query language. It is a measurement of how much of a database's
meaning lives outside its schema -- in column values that use three spellings for
the same state, in a `status` field whose codes were documented in a wiki that
moved, in the fact that this organisation's fiscal year starts in April.

A human analyst scoring 92.96% is not better at SQL. They have worked there for
two years.

The last table shows the gradient. At {0.0:.0%} realism the end-to-end figure is
{rl[0.0][0]:.1%} -- roughly what clean-benchmark results look like -- and at
{1.0:.0%} it is {rl[1.0][0]:.1%}. The SQL column barely moves across that entire
range: {rl[0.0][1][3]:.0%} to {rl[1.0][1][3]:.0%}.

**Progress measured on clean schemas transfers to realistic databases only in the
component that was never the bottleneck.** Which is why cite:yu2018spider's
database split -- unseen schemas at test time -- was the right design and still
was not enough: the schemas were unseen but they were clean.

Two practical readings follow.

**Effort spent on the model's SQL ability is nearly wasted.** The counterfactual
puts it at {cf['SQL construction'][1]:+.1%}.

**Effort spent on grounding is not, and most of it is not modelling work.** Column
descriptions, value dictionaries, documented business definitions, a sample of
actual cell contents in the prompt -- these are the interventions that move
{cf['value grounding'][1]:+.1%} and {cf['external knowledge'][1]:+.1%}, and they
are database documentation rather than machine learning.""")
```

The second listing asks what can tell a wrong query apart from a right one.

```python {tier=A name=execution-is-not-correctness}
"""What a generated query can be, and what can tell the difference.

Benchmarks report EXECUTION ACCURACY: run the generated query and the reference
query, compare result sets. That is the right metric for a benchmark and it is
unavailable in production, where there is no reference query -- if there were, you
would have run it.

So a production system has to distinguish five outcomes using only what it can
observe (eq:execution-is-not-correctness):

  syntax error     rejected by the parser
  runtime error    parses, fails on execution
  empty result     runs, returns nothing
  plausible wrong  runs, returns rows, and they are the wrong rows
  correct          runs, returns the right rows

Four of those five announce themselves. The fourth does not, and the previous
listing said grounding failures dominate on realistic databases -- which is
exactly the failure mode that produces a valid query against the wrong column.
"""
import numpy as np

rng = np.random.default_rng(4549)

M = 80000

# Given a failure of each kind, how it presents. Rows sum to 1.
# (failure type, syntax, runtime, empty, plausible-wrong)
PRESENTS = {
    "schema linking":     (0.02, 0.31, 0.14, 0.53),
    "value grounding":    (0.00, 0.02, 0.37, 0.61),
    "external knowledge": (0.00, 0.01, 0.06, 0.93),
    "SQL construction":   (0.34, 0.29, 0.11, 0.26),
}
# Share of failures attributable to each, on a realistic database (bj1's result).
MIX = {"schema linking": 0.393, "value grounding": 0.361,
       "external knowledge": 0.188, "SQL construction": 0.057}
P_FAIL = 0.743          # 1 - 25.7% end-to-end, from the previous listing

# What each available check catches, by presentation.
# (check, cost in seconds, [syntax, runtime, empty, plausible-wrong])
CHECKS = [
    ("parse",              0.01, (1.00, 0.00, 0.00, 0.00)),
    ("execute",            0.90, (1.00, 1.00, 0.00, 0.00)),
    ("non-empty",          0.90, (1.00, 1.00, 1.00, 0.00)),
    ("row-count bounds",   1.20, (1.00, 1.00, 1.00, 0.21)),
    ("aggregate reconcile", 4.50, (1.00, 1.00, 1.00, 0.48)),
    ("human reads the SQL", 90.0, (1.00, 1.00, 1.00, 0.62)),
]


def simulate(m=M):
    """Assign each run an outcome."""
    fails = rng.random(m) < P_FAIL
    kinds = list(MIX)
    w = np.array([MIX[k] for k in kinds], dtype=float)
    which = rng.choice(len(kinds), size=m, p=w / w.sum())
    pres = np.full(m, -1, dtype=np.int64)      # -1 = correct
    for i, k in enumerate(kinds):
        sel = fails & (which == i)
        n = int(sel.sum())
        if n:
            q = np.array(PRESENTS[k], dtype=float)
            pres[np.flatnonzero(sel)] = rng.choice(4, size=n, p=q / q.sum())
    return pres


pres = simulate()
LABELS = ["syntax error", "runtime error", "empty result", "plausible wrong"]

print(f"{M:,} generated queries against a realistic database, at the previous")
print(f"listing's {1 - P_FAIL:.1%} end-to-end accuracy.")
print()
print(f"{'outcome':>18}{'share':>9}{'announces itself':>19}")
print("-" * 46)
dist = {}
for i, lab in enumerate(LABELS):
    v = float((pres == i).mean())
    dist[lab] = v
    print(f"{lab:>18}{v:>9.1%}{('yes' if i < 3 else 'NO'):>19}")
dist["correct"] = float((pres < 0).mean())
print(f"{'correct':>18}{dist['correct']:>9.1%}{'--':>19}")
print()
print(f"   Of the {1 - dist['correct']:.1%} that are wrong, "
      f"{dist['plausible wrong'] / (1 - dist['correct']):.1%} run cleanly and "
      f"return rows.")

print()
print()
print("How each failure kind presents. Grounding failures produce VALID queries")
print("against the wrong thing; construction failures mostly crash.")
print()
print(f"{'failure kind':>20}" + "".join(f"{l:>17}" for l in LABELS))
print("-" * 88)
for k in MIX:
    print(f"{k:>20}" + "".join(f"{v:>17.0%}" for v in PRESENTS[k]))

print()
print()
print("What each check is worth. 'Caught' is the share of ALL wrong queries")
print("this check would stop.")
print()
print(f"{'check':>22}{'cost (s)':>10}{'caught':>10}{'ships wrong':>13}")
print("-" * 55)
tab = {}
n_wrong = 1 - dist["correct"]
for name, cost, powers in CHECKS:
    caught = sum(dist[LABELS[i]] * powers[i] for i in range(4))
    tab[name] = (cost, caught / n_wrong, n_wrong - caught)
    print(f"{name:>22}{cost:>10.2f}{caught / n_wrong:>10.1%}"
          f"{n_wrong - caught:>13.1%}")

print()
print()
print("The marginal value of each step up the ladder, and what it costs.")
print()
print(f"{'from -> to':>44}{'extra caught':>14}{'extra sec':>11}")
print("-" * 69)
mg = {}
for a, b in zip(CHECKS, CHECKS[1:]):
    d_catch = tab[b[0]][1] - tab[a[0]][1]
    d_cost = b[1] - a[1]
    mg[b[0]] = (d_catch, d_cost)
    print(f"{f'{a[0]} -> {b[0]}':>44}{d_catch:>14.1%}{d_cost:>11.2f}")

print()
print()
print("And what a wrong-but-plausible result costs downstream, since it is the")
print("one that gets used. Analyses built on a shipped query:")
print()
print(f"{'check in place':>22}{'wrong queries shipped':>23}"
      f"{'bad decisions / 100':>21}")
print("-" * 66)
DECISION_RATE = 0.35        # share of query results that inform a decision
dn = {}
for name, cost, powers in CHECKS:
    ships = tab[name][2]
    dn[name] = (ships, ships * DECISION_RATE * 100)
    print(f"{name:>22}{ships:>23.1%}{ships * DECISION_RATE * 100:>21.1f}")

print(f"""
The first table is the number that should govern how these systems are deployed.

Of the {1 - dist['correct']:.1%} of queries that are wrong,
{dist['plausible wrong'] / (1 - dist['correct']):.1%} **run cleanly and return
rows**. They do not announce themselves in any way. A user asks a question, gets a
table, and the table is wrong.

The second table says why, and it follows from the previous listing. Grounding
failures produce a query that is perfectly valid SQL against the wrong column or
the wrong value -- external-knowledge failures present as plausible-wrong
{PRESENTS['external knowledge'][3]:.0%} of the time. Construction failures mostly
crash: {PRESENTS['SQL construction'][0] + PRESENTS['SQL construction'][1]:.0%}
error out.

**The failure mode that dominates realistic databases is also the one that is
invisible** (eq:execution-is-not-correctness). Those two facts are the same fact:
a grounding error is by construction a well-formed query about the wrong thing.

The check ladder has a free rung in it. Going from `execute` to `non-empty` catches
{mg['non-empty'][0]:+.1%} more of all wrong queries at
{mg['non-empty'][1]:.2f} extra seconds -- **because you have already run the
query**. The result set is sitting there; nobody looked at whether it was empty.

That is the cheapest correctness intervention in this part and a large number of
deployed text-to-SQL systems do not do it, because "the query executed" is where
the success path ends.

The paid rungs are worth their cost in one case and not the other.
`aggregate reconcile` -- computing a total from the result and comparing it
against an independently known figure -- catches {mg['aggregate reconcile'][0]:+.1%}
more for {mg['aggregate reconcile'][1]:.1f} seconds. A human reading the SQL
catches {mg['human reads the SQL'][0]:+.1%} more for
{mg['human reads the SQL'][1]:.0f} seconds.

**The automated reconciliation is worth about twice as much as the human read and
costs about one twentieth as much**, which is ch:ag-security's structure-over-
vigilance ordering arriving in a query pipeline. And the human read has
ch:ag-termination's problem on top: it is a per-query cost, so its effectiveness
falls with volume in exactly the setting that generates volume.

The last table converts this into the thing that matters. At
{DECISION_RATE:.0%} of query results informing a decision, a system with only
execution checking produces {dn['execute'][1]:.1f} decisions per hundred made on
wrong numbers. With the free non-empty check, {dn['non-empty'][1]:.1f}. With
reconciliation, {dn['aggregate reconcile'][1]:.1f}.

So the deployment advice is narrow and specific.

**Never report success on execution alone.** It certifies
{tab['execute'][1]:.1%} of the wrong queries as fine.

**Check for an empty result. It is free.**

**Reconcile one aggregate against a known figure.** It is the best paid check
available and it is a few lines of SQL.

**And show the user the query, not just the answer.** Not because they will read it
-- the human-read row says most will not -- but because it is the only artefact
that makes a grounding error discoverable by the one person who knows what the
question meant.""")
```

## 9. Practical Example

The first listing gives each sub-problem two success rates: one on a clean benchmark,
and one on a realistic database:

```
         sub-problem    clean   realistic     drop
--------------------------------------------------
      schema linking      93%         71%     -22%
     value grounding      97%         62%     -35%
  external knowledge      95%         68%     -27%
    SQL construction      88%         86%      -2%
```

Multiplied together, that gives $75.4\%$ overall on clean databases and $25.7\%$ on
realistic ones. Here is each sub-problem's share of the failures:

```
    first failure at     clean   realistic
------------------------------------------
      schema linking     28.1%       39.3%
     value grounding     11.9%       36.1%
  external knowledge     18.1%       18.8%
    SQL construction     41.9%        5.7%
```

**SQL building goes from the biggest source of failure to almost nothing.** Now the
"what if" test:

```
                  realistic, as is     25.7%
     SQL construction made perfect     26.2%  (+0.4%)
            grounding made perfect     73.5%  (+47.8%)
```

That is $+0.4$ against $+47.8$ ({{eq:grounding-not-syntax}}). And as databases get
more realistic, the SQL column barely moves — from $88\%$ to $86\%$ — while the
overall score falls from $75.4\%$ to $25.7\%$. **Progress measured on clean schemas
only carries over in the part that was never holding things back.**

The second listing takes that mix of failures and asks how each one shows up:

```
           outcome    share   announces itself
----------------------------------------------
      syntax error     2.1%                yes
     runtime error    11.0%                yes
      empty result    15.6%                yes
   plausible wrong    45.6%                 NO
           correct    25.7%                 --
```

**Of the wrong queries, $61.4\%$ run without errors and return rows**
({{eq:silent-failure-dominates}}). Here is why:

```
        failure kind     syntax error    runtime error     empty result  plausible wrong
----------------------------------------------------------------------------------------
      schema linking               2%              31%              14%              53%
  external knowledge               0%               1%               6%              93%
    SQL construction              34%              29%              11%              26%
```

Grounding failures produce valid queries about the wrong thing. SQL-building failures
crash. **The failure mode that dominates on realistic databases is the one you cannot
see — and those are the same fact.**

Here is the check ladder:

```
                 check  cost (s)    caught  ships wrong
-------------------------------------------------------
                 parse      0.01      2.8%        72.2%
               execute      0.90     17.6%        61.2%
             non-empty      0.90     38.6%        45.6%
      row-count bounds      1.20     51.5%        36.0%
   aggregate reconcile      4.50     68.1%        23.7%
   human reads the SQL     90.00     76.7%        17.3%
```

And here is what each extra rung adds:

```
                                  from -> to  extra caught  extra sec
---------------------------------------------------------------------
                        execute -> non-empty         21.0%       0.00
     row-count bounds -> aggregate reconcile         16.6%       3.30
  aggregate reconcile -> human reads the SQL          8.6%      85.50
```

**Checking for an empty result catches $21.0$ points at no extra cost**
({{eq:free-check-before-paid-check}}), because the query has already run. And
automated reconciliation catches roughly twice what a human SQL review catches, at one
twenty-fifth of the cost. That is the same ordering as in {{ch:ag-security}}: built-in
structure beats human watchfulness.

Further down the line, suppose $35\%$ of results feed into a decision:

```
        check in place  wrong queries shipped  bad decisions / 100
------------------------------------------------------------------
               execute                  61.2%                 21.4
             non-empty                  45.6%                 16.0
   aggregate reconcile                  23.7%                  8.3
```

## 10. Production Considerations

Invest in grounding, not in SQL. Column descriptions, lists of values and written
metric definitions are worth $+47.8$ points, against $+0.4$ for a better generator.
And they are documentation work.

Put sampled values in the prompt for low-cardinality columns. Follow the volatility
rule from {{ch:mcp-primitives}}: stable lists of codes, yes; live data, no.

Treat schema linking as a retrieval problem, and measure its recall directly. A
missed table turns into a confident query against a believable wrong one.

Never report success just because a query ran. That would pass $61\%$ of wrong
queries as fine.

Check for empty results. It is free, and it catches twenty-one points.

When a result is empty, return the distinct values that really are in the filtered
columns. That explains the failure and gives the retry the grounding it needs.

Wrap database errors with schema information before passing them back to the model.

Build one aggregate reconciliation. It is the best paid check available, and it takes
only a few lines of SQL.

And show the generated query to the user — as advice, not as a gate. It is the only
way a grounding error can be fixed for good.

## 11. Common Mistakes

**Reading the accuracy gap as a gap in SQL writing.** SQL building is only $5.7\%$ of
failures on realistic databases.

**Improving the model to fix grounding.** The missing information is not in the
model's input. A more capable model does not know more facts about your company.

**Treating "it ran" as success.** The most common failure mode runs fine.

**Not checking for empty results.** It is free, and worth twenty-one points.

**Passing raw database errors back.** You hand the model an unhelpful message when a
helpful one was available.

**Requiring a human to review every SQL query.** It gives poor value per second, and
people stop paying attention over time.

**Loading fast-changing sample values in advance.** That brings the staleness problem
from {{ch:mcp-primitives}} into the prompt.

## 12. Failure Modes

*Believable wrong answer.* The typical failure: a valid query, the wrong column, a
plausible number, and no error anywhere.

*Silent empty result.* A filter matches nothing, and the system says "no results
found" instead of flagging a likely grounding error.

*Out-of-date convention.* A metric definition has changed, but the system still uses
the old one and nothing shows it.

*Confidence about the wrong table.* Schema retrieval misses the right table, and the
system writes a query against a similar one.

*Injection through data.* This is the attack route from {{cite:greshake2023indirect}}:
text hidden in table cells gets copied into the prompt as sampled values, and the
model may follow it as an instruction. It is a real cost of the most valuable
grounding fix.

## 13. Alternatives

**A semantic layer.** Define metrics once, in one place, and let the model query the
semantic layer instead of the raw tables. This tackles
{{eq:meaning-lives-outside-the-schema}} head on, by moving convention *into* the
schema. It is the strongest structural answer available.

**Curated query templates.** This is the router from {{ch:ag-what-is-an-agent}}. List
the common questions, turn them into templates with blanks to fill in, handle those
safely, and refuse the rare unusual ones.

**Retrieval over past queries.** A company's log of past queries holds its
conventions. Fetching similar questions that were answered before gives grounding
that no schema contains.

**A human checks the query.** This is right where the stakes are high, as long as you
remember the warning about volume from {{ch:ag-termination}}.

**Not offering free-form questions at all.** This is a fair choice when the silent
failure rate is too high and no reconciliation check is available.

## 14. Evaluation

Measure your four sub-problems separately. Overall accuracy hides which one is
holding you back, and each needs a completely different fix.

Measure how failures show up. Of your wrong queries, how many ran and returned rows?
That number decides your whole checking strategy, and nobody collects it.

Measure schema retrieval recall, using questions where you know the correct tables.

Report accuracy on *your* database, not on a benchmark. In
{{sec:9-practical-example}}, moving from clean to realistic data takes the overall
score from $75.4\%$ to $25.7\%$, with exactly the same skill on each sub-problem.

Track empty results as their own category, and check a sample of them for grounding
errors.

And measure how often a shown query led a user to correct the system. That is the
only feedback loop here that improves the underlying problem.

## 15. Advanced Concepts

**Building value dictionaries automatically.** Profiling low-cardinality columns, and
keeping an up-to-date list of their values, is mechanical work. It directly attacks
the biggest sub-problem gap. {{maturity:EMERGING}}.

**Mining conventions from query logs.** Work out what "active" means from how
analysts have filtered on it in the past, rather than from documentation nobody
wrote.

**Finding reconciliation targets automatically.** Automatically spot quantities that
should agree, so the best paid check in {{sec:7-internal-mechanics}} does not need a
person to set it up for each query.

**Calibrated abstention.** *Abstention* means the system declines to answer;
*calibrated* means its confidence matches how often it is right. A system that says
"I am not sure I have the right tier codes" turns a silent failure into a visible
one. Calibration on grounding uncertainty in particular has not been studied.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The check-strong-build-weak rule from {{ch:aids-stack}} applies inside this chapter.
Running the query and reconciliation are the strong verifiers. The weak one — knowing
whether the question was understood — is where the remaining errors sit.

The retrieval results from {{ch:mcp-schemas}} carry straight over to schema linking at
warehouse scale. That includes the finding that fewer well-described candidates beat
more briefly described ones.

The volatility rule from {{ch:mcp-primitives}} decides which sample values belong in a
prompt.

The error-message result from {{ch:ag-tool-calling}} explains why wrapping database
errors is worth doing. The ordering from {{ch:ag-security}} explains why
reconciliation beats review.

Coming next: {{ch:aids-agentic-eda}} moves into the part of the pipeline with no
verifier at all. There, this chapter's reconciliation trick has nothing to match it.

## 17. Exercises

1. Measure the four sub-problem rates on your own database. Write questions that test
   each one on its own.

2. Add sampled values to the prompt for low-cardinality columns. Measure the change in
   value-grounding failures in particular.

3. Build the empty-result investigation: return the distinct values from the filtered
   columns. Measure how often the retry then succeeds.

4. Build one aggregate reconciliation. Plant grounding errors, and measure how many it
   catches.

5. Add a semantic layer to the first listing, with convention moved into the schema.
   How much of the grounding gap does it close?

6. Measure schema retrieval recall, and see how it relates to your rate of believable
   wrong answers.

## 18. Interview Questions

1. Text-to-SQL scores $40\%$ on realistic databases. Where is the gap?

2. Why does a human analyst score $93\%$? What would you have to give a model to match
   it?

3. Your system reports that $95\%$ of queries run successfully. What have you learned?

4. What is the cheapest check you are probably not doing?

5. A user gets an empty result. What should the system return?

6. Would you have a human review generated SQL?

## 19. Research Questions

1. Can lists of column values be kept up to date automatically, and fresh enough?

2. Can a company's conventions be mined from query logs reliably enough to replace
   documentation?

3. Can reconciliation targets be found automatically, instead of being set by hand?

4. Can uncertainty about grounding be separated from other kinds of uncertainty well
   enough to support calibrated abstention?

5. How much of the human score comes from time at the company? Does a new analyst pick
   it up faster than a model does?

## 20. Chapter Summary

{{cite:li2023bird}} reported $40.08\%$ execution accuracy against $92.96\%$ for humans
on realistic databases. The gap is not where it seems to be. Break the task into parts,
and SQL building causes $41.9\%$ of failures on a clean benchmark schema, but only
$5.7\%$ on a realistic database. The three grounding problems cause $94.2\%$. Making
SQL building perfect is worth $+0.4$ points. Making grounding perfect is worth $+47.8$
({{eq:grounding-not-syntax}}).

**The hard part of text-to-SQL is not SQL.** The human score reflects time at the
company, not skill. The analyst knows the tier codes, the metric definitions and which
table was retired. **Meaning lives outside the schema**
({{eq:meaning-lives-outside-the-schema}}). The fixes that close the gap — column
descriptions, lists of values, written metric definitions — are documentation, not
modelling.

Real use makes it worse, because execution accuracy needs a reference query that real
use does not have. Using only what a system can see, **$61.4\%$ of wrong queries run
without errors and return rows** ({{eq:silent-failure-dominates}}). That follows
directly from the task's structure: a grounding error *is* a well-formed query about the
wrong thing.

The check ladder has a free rung. **Checking for an empty result catches $21.0$ points
at no extra cost**, because the query has already run
({{eq:free-check-before-paid-check}}). Automated aggregate reconciliation catches
$+16.6$ more for $3.3$ seconds. A human reading the SQL catches $+8.6$ more for
$85.5$ seconds — roughly half the value at twenty-five times the cost. That is the
"structure over vigilance" ordering from {{ch:ag-security}}, inside a query pipeline.

If $35\%$ of results feed into a decision, the choice matters. With checks only on
whether the query ran, you get $21.4$ bad decisions per hundred. With reconciliation,
you get $8.3$.

## 21. Further Reading

Read {{cite:yu2018spider}} for the database split that turned this into a
generalisation problem. Read {{cite:li2023bird}} for the realism that showed where the
difficulty really is — read its discussion of dirty values and outside knowledge
directly.

Read {{cite:huang2024dacode}} for what happens when text-to-SQL is one stage of an
agent task rather than the whole task. Read {{cite:testini2025dsautomation}} for why
this activity is so much better measured than the ones around it.

Read {{ch:mcp-schemas}} for schema linking as retrieval, {{ch:mcp-primitives}} for what
belongs in the prompt, and {{ch:ag-tool-calling}} for why database error messages are
worth rewriting.
