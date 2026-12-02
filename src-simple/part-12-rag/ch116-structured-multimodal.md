---
id: rag-structured
number: 116
part: XII
tier: full
status: draft
requires: [rag-ingestion, rag-chunking, rag-indexing, rag-advanced-retrieval,
           rag-agentic, emb-what-they-are, llm-function-calling,
           llm-structured-output]
provides: [structured-retrieval, query-generation-as-retrieval, schema-retrieval,
           aggregate-unreachability, table-representation, execution-observability,
           visual-document-retrieval]
citations: [yu2018spider, li2023bird, lei2025spider2, faysse2025colpali,
            khattab2020colbert, liu2023lost, gao2023ragsurvey]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Prove that a top-$k$ retriever cannot answer an aggregate question over a
  table, and cannot check a numeric condition. A *top-k retriever* is a search
  that returns the k items most similar to your question. An *aggregate* is a
  number computed from many rows, such as a total or an average. You will also
  say which property of embeddings causes each failure. (An *embedding* is a list
  of numbers that stands for a piece of text, so that similar texts get similar
  numbers.)
- Recognise that retrieving from structured data means **writing a query**. The
  retrieval problem does not go away. It moves to the *schema* — the description
  of which tables and columns exist.
- Show that schema retrieval has a best setting somewhere in the middle, because
  both of its ways of failing are total. Use this to explain the gap between
  published text-to-SQL benchmarks. (*Text-to-SQL* means turning a plain-English
  question into a database query written in SQL.)
- Choose how to represent tables that sit inside text documents.
- Say what running a query gives you for free that text retrieval has to pay
  for.

## 2. Why This Matters

Everything in this part of the book has assumed that knowledge is **text you
find by similarity**. But much of what an organisation actually knows is not like
that. It is rows in a data warehouse (a large company database), tables inside
PDFs, and pages that are really pictures.

The reflex is to turn it all into text and embed it. You *serialise* the row
(write it out as a line of text), caption the image, and flatten the table into
sentences. That reflex is usually wrong. This chapter explains why, and what to
do instead.

The strongest reason is a matter of logic, not of experiment. **A top-$k$
retriever cannot compute a SUM.** An aggregate depends on *every* row that
matches. So no choice of $k$ of them contains the answer. This is the same argument as
{{ch:rag-graph}}'s global questions. But there, sampling a few rows from each
group gave a decent estimate (a *stratified-sampling* escape). Here there is no
such escape. Pre-computed summaries do not save you either. You cannot know in
advance which of a huge number of possible aggregates someone will ask for.
{{sec:9-practical-example}} measures a retrieval system that only gets close to
the right total once it has retrieved *half the table*. That is not a retrieval
system getting better. It is reading the whole table, at the price of a language
model (LLM) reading it. In plain words: it is like counting a shop's takings by
asking a very expensive accountant to read every receipt aloud.

So the question to ask about any source of knowledge is not "how do I embed
this?" It is: **does this data already have a query language?** If it does,
retrieval means writing a query. The vector index (the store of embeddings) then
gets a different job: finding the *schema*, not the data. This move is the
backbone of the chapter. {{sec:9-practical-example}} shows that the moved problem
is where text-to-SQL really fails. Keep the model's quality fixed. Grow the
schema from a small teaching database to a real warehouse. End-to-end accuracy
drops by a factor of **ten**.

{{maturity:MATURE}} Text-to-SQL on small schemas. {{maturity:EMERGING}} Schema
retrieval at warehouse scale, and visual document retrieval
({{cite:faysse2025colpali}}). That last one is the most interesting recent
argument in this part of the book. If the *parser* (the software that pulls text
out of documents) is what destroys the tables, one option is to get rid of the
parser.

## 3. Prerequisites

You will need these earlier chapters:

- {{ch:rag-ingestion}} for what parsing does to tables, and
  {{eq:table-recoverability}}.
- {{ch:rag-indexing}} for {{eq:no-order-in-embedding}}, which explains half of
  this chapter's negative results.
- {{ch:rag-chunking}}'s {{eq:chunk-dilution}} and
  {{ch:rag-advanced-retrieval}}'s {{eq:contextual-augmentation}}, for how to
  represent tables.
- {{ch:llm-function-calling}} for {{eq:max-distractor}} and the tool loop.
- {{ch:llm-structured-output}} for generating a query that is valid.
- {{ch:rag-agentic}} for the loop that a failed query goes back into.

## 4. Intuitive Explanation

### Three kinds of non-text, and only one question

| Source | Has a query language? | So retrieval means |
|---|---|---|
| a warehouse table | **yes** — SQL | generating SQL; retrieving the *schema* |
| a table inside a PDF | no | choosing a representation |
| a page that is an image | no | choosing what to embed |

**The first row is the one people get wrong**, and it costs them. Faced with a
database, the instinct is to turn the rows into sentences and put them in the
vector index, because that machinery is already built. The result is a system
that can look up a customer by name. But it cannot answer any of the questions a
database exists to answer.

### Why embedding rows fails, precisely

There are two separate failures. Keep them apart, because they have different
fixes.

**Numeric conditions (predicates).** "Accounts billing more than a million" is a
comparison. {{ch:rag-indexing}} showed that embeddings do not capture which
number is bigger. To an *encoder* (the model that makes embeddings), `1,240,000`
and `980,000` are just two unrelated strings of tokens. Nothing in the geometry
says one is larger. So similarity search can find *the right area* — accounts,
billing — and then returns rows that are basically random with respect to the
condition. Measured: recall **0.041** against SQL's 1.000. (*Recall* is the share
of the correct rows you actually found.) In plain words: the search found about
four in every hundred of the right accounts, while SQL found all of them.

**Aggregates.** "Total revenue in EMEA" depends on every row that matches. (EMEA
is the sales region Europe, Middle East and Africa.) This is not a hard retrieval
problem. **It is not a retrieval problem at all.** No top-$k$ set contains a SUM.
And unlike {{ch:rag-graph}}'s global questions, you cannot escape by
pre-computing summaries. The number of aggregates someone might ask for is
*combinatorial* — it explodes as you combine columns, operations and filters.

**The right answer is to stop indexing the data and start querying it.**

### Where the problem goes instead

To generate SQL, the model needs to know the schema. A warehouse schema is too
big to fit in a *context window* (the amount of text the model can read at once).
So something has to choose which tables and columns to show the model. And
*that* is a text retrieval problem, over column names and descriptions.

**The retrieval problem did not disappear. It moved from the rows to the
schema.** And it got harder in one specific way: **both ways of failing are
total.** A column that is not retrieved cannot appear in the query. So the query
cannot be written, however good the model is. A column that is retrieved but not
needed is a *distractor*. {{ch:llm-function-calling}} showed that the model picks
the right item less often as distractors pile up. So both recall and *precision*
(the share of shown columns that are actually needed) matter completely. Their
combined effect has a sharp best point somewhere in the middle. In plain words:
show too few columns and the right one is missing; show too many and the model
gets lost.

This is why text-to-SQL looks solved on a teaching database and falls apart on a
real warehouse. The benchmarks say so directly. The same kind of system scores
in the nineties (percent) on small schemas from many subjects
({{cite:yu2018spider}}). It scores far lower on large, realistic ones
({{cite:li2023bird}}), and lower again on company-scale workflows
({{cite:lei2025spider2}}). **Read that slide as a measure of schema retrieval,
not of SQL writing.**

### The compensation: execution

Structured retrieval gets one thing for free that cost {{ch:rag-corrective}} a
whole chapter. **You can run a generated query.** Syntax errors, missing columns,
type errors and empty results all show up without a grader. That is exactly the
*step observability* — the ability to see a failed step — that {{ch:rag-agentic}}
found to be the part a loop depends on.

The catch is that this observability is only *partial*. A query that runs and
returns the wrong rows is wrong in silence. Silent errors in SQL are worse than
in text, because a table of numbers looks official and trustworthy.

## 5. Formal Explanation

### 5.1 Aggregates are unreachable

Let the table be rows $\mathcal{R} = \{r_1, \dots, r_N\}$. Let a query ask for
$A = \bigoplus_{r \in \mathcal{R} : \phi(r)} g(r)$ for a predicate $\phi$ and an
associative operator $\oplus$. In plain words: pick the rows that pass a
condition, take a value from each, and combine them with something like + or
max. (*Associative* means the grouping does not matter, as with adding numbers.)
A retriever returns $S \subseteq \mathcal{R}$,
$|S| = k$ — a subset of exactly k rows. Then

$$ \hat{A}(S) = \bigoplus_{r \in S : \phi(r)} g(r) = A \iff \{r : \phi(r)\} \subseteq S $$ (eq:aggregate-unreachable)

So the retrieval gives the right answer **only when it has retrieved every row
that qualifies**. For $|\{r : \phi(r)\}| \gg k$ — far more matching rows than k —
the answer is wrong by design. And it is wrong in one *fixed* direction: a SUM
computed from a subset is too low, every time.

Compare {{ch:rag-graph}}'s {{eq:global-aggregate}}. There, summaries of each
community gave a stratified estimate that worked. Here they cannot, because a
summary would have to pre-compute the exact aggregate asked for, and

$$ |\{\text{possible aggregates}\}| = |\text{columns}| \times |\text{operators}| \times |\text{group-bys}| \times |\text{predicates}| $$ (eq:aggregate-combinatorics)

is combinatorial. Multiply even modest numbers of columns, operators, groupings
and filters and you get millions of possible questions. **Pre-computing them all
is exactly what a database's query engine refuses to do, for the same reason.**
It computes each answer when asked instead.

### 5.2 Numeric predicates are unrepresentable

{{ch:rag-indexing}}'s {{eq:no-order-in-embedding}} says an embedding space has no
built-in ordering that tracks a numeric field. Concretely, take a serialised row
that contains a value $v$:

$$ \text{sim}\big(q_{>\theta},\, \text{emb}(r_v)\big) \;\not\propto\; \mathbb{1}[v > \theta] $$ (eq:predicate-unrepresentable)

In plain words: how similar the query "more than θ" is to the row does not rise
with whether the value is actually more than θ. So a search for a threshold
returns matching rows at their ordinary *base rate* — the share you would get by
picking at random — within whatever *categorical* signal (like region or product
type) the query does carry:

$$ \text{precision} \approx \Prob\big[\phi(r) \mid r \text{ matches the categorical part}\big] $$ (eq:predicate-base-rate)

{{eq:predicate-base-rate}} is a strong claim, and {{sec:9-practical-example}}
tests it. Measured precision is 0.153 against a base rate of 0.20. In other
words, the retriever does basically nothing about the condition. Picking at
random would do about as well.

### 5.3 Retrieval as query generation

$$ q \;\xrightarrow{\;\text{LLM}\;}\; \text{SQL} \;\xrightarrow{\;\text{engine}\;}\; \text{rows} \;\xrightarrow{\;\text{LLM}\;}\; \text{answer} $$ (eq:query-generation-pipeline)

The retrieval step is the first arrow. It succeeds only if the schema the model
was shown contains everything the query needs:

$$ \Prob[\text{correct answer}] = \underbrace{\Prob[\text{needed columns} \subseteq \text{shown}]}_{\text{schema recall}} \times \underbrace{\Prob[\text{correct SQL} \mid \text{shown}]}_{\text{generation}} $$ (eq:text-to-sql-factored)

**The first factor is a hard ceiling.** No improvement in the second factor can
bring back a column the model was never shown:

$$ \Prob[\text{needed} \not\subseteq \text{shown}] \;\Longrightarrow\; \Prob[\text{correct}] = 0, \quad \text{regardless of model} $$ (eq:schema-recall-hard-ceiling)

In plain words: a brilliant chef still cannot cook a dish if the key ingredient
was never delivered to the kitchen.

### 5.4 The schema-retrieval optimum

Suppose you show $k$ columns, of which $n$ are needed. That leaves $k - n$
distractors. {{eq:max-distractor}} says the generation factor decays as
distractors are added. Model that decay as exponential with *half-life* $H$ —
every H extra distractors halve the chance of correct SQL:

$$ \Prob[\text{correct}] = R(k) \cdot p_0 \cdot 2^{-(k-n)/H} $$ (eq:schema-budget-optimum)

Here $R(k)$, the schema recall, goes up as you show more columns, and the second
factor goes down. **Both are total failures.** A query that cannot be written and
a query that is wrong score the same: zero. So the product peaks strictly
somewhere in the middle. And the peak gets lower as the schema grows, because $R(k)$ shifts to the right (you need more columns to catch the needed ones) while
the distractor penalty does not move.

$$ \frac{\partial k^{*}}{\partial |\text{schema}|} > 0, \qquad \frac{\partial\, \Prob[\text{correct}](k^{*})}{\partial |\text{schema}|} < 0 $$ (eq:schema-scaling)

In plain words: as the schema grows, the best number of columns to show goes up,
and the best score you can reach goes down. {{eq:schema-scaling}} is the
mechanism behind the slide in benchmark scores, and {{sec:9-practical-example}}
shows it. The best budget rises from 25 to 100 columns, while the best reachable
score falls from 0.821 to 0.084 — **with the model kept the same.**

### 5.5 Execution observability

$$ o_{\text{syntax}} \approx 1, \qquad o_{\text{empty}} \approx 1, \qquad o_{\text{wrong rows}} \approx 0 $$ (eq:execution-observability)

Here o stands for observability: about 1 means you almost always see the
problem, about 0 means you almost never do. Put this into {{ch:rag-agentic}}'s
{{eq:loop-degenerates}}. An agentic loop over SQL has *high* observability for
failures the database engine reports, and *zero* for errors of meaning
(*semantic* errors). So the loop fixes syntax quickly, then settles confidently on
the wrong query. That is the typical failure of SQL agents. It is also why "the
query ran" is not a measure of quality.

### 5.6 Tables inside text

A table inside a document has no query engine. So your choice is how to represent
it. Write $H$ for the header (the row of column names) and $r_i$ for a row:

$$ \text{idx}(r_i) = H \Vert r_i \quad\text{(row-wise, header-augmented)}, \qquad \text{idx}(T) = \text{serialise}(T) \quad\text{(whole-table)} $$ (eq:table-representations)

The first option is exactly {{ch:rag-advanced-retrieval}}'s
{{eq:contextual-augmentation}}, which adds missing context to a chunk. **A table
row without its header is the purest orphan chunk in the book** — a chunk that
makes no sense on its own. `EMEA | 1,240,000 | 18%` carries no topic at all. Is
that revenue? Head count? Growth? The second option runs into
{{eq:chunk-dilution}}. A fifty-row table averages out to a vector that describes
nothing in particular.

The fix follows the same rule as {{ch:rag-advanced-retrieval}}: **index the row
with its header, and send the whole table.** Keep the unit you search small and
specific. Keep the unit you hand to the model complete.

## 6. Mathematical Foundation

### 6.1 The aggregate error, worked

Take a region with $M = 750$ rows and an average revenue of $\bar{v}$ per row, so $A = 750
\bar{v}$. You retrieve $k$ rows, of which $m$ match the region. The naive estimate
— the model simply adds up what it sees — is

$$ \hat{A} = m \bar{v}, \qquad \frac{|\hat{A} - A|}{A} = 1 - \frac{m}{M} $$ (eq:aggregate-error)

**The relative error is one minus the fraction of the group you retrieved.** At $k =
40$, $m \le 40$, so the error is at least $1 - 40/750 = 0.947$. That means the
total is at least 94.7% too low. {{sec:9-practical-example}} measures 0.958. This
is not a limit that a better retriever can improve. It improves only by
retrieving more rows.

To get within 10% of the true answer, you must retrieve 90% of the group. **At
that point you have read through the whole table with a language model in the
loop.** That costs perhaps five orders of magnitude (about 100,000 times) more
than `SELECT SUM(revenue) WHERE region='EMEA'`.

> **MATH NOTE:** A statistician would object that $\hat{A} = m\bar{v}$ is the
> wrong estimator. Scaling it up by $M/k$ gives an *unbiased* one — one that is
> right on average. True, but it does not rescue the design. The scaled estimator
> needs you to know $M$, the number of rows in the group. That is a `COUNT`, which
> is another aggregate. And even an unbiased estimate has a spread (a *variance*)
> set by the sample size. So a confident-sounding total would carry an error bar
> that nobody shows. The deeper point stands. {{eq:aggregate-unreachable}} says an
> exact answer needs the whole qualifying set. Anything less is estimation
> dressed up as retrieval.

### 6.2 Where the schema optimum sits

Take the derivative of {{eq:schema-budget-optimum}} with respect to $k$, treating
$R$ as a smooth curve. Setting it to zero gives the best point:

$$ \frac{R'(k)}{R(k)} = \frac{\ln 2}{H} $$ (eq:schema-first-order)

**The best point is where schema recall's relative growth rate falls to
$\ln 2 / H$.** That is a constant fixed by how well the model tolerates
distractors. Because $R(k)$ levels off (it *saturates*), its relative growth only
ever falls. So the curve crosses that constant exactly once.

At $H = 120$, $\ln 2 / H = 0.0058$. So keep adding columns as long as each 1%
increase in $k$ buys at least a 0.58% increase in recall. In plain words: add
columns while they still pull their weight. This is a rule you can apply to a
measured recall curve without any model of the schema at all.

### 6.3 The factored benchmark gap

Apply {{eq:text-to-sql-factored}} to published results. Say a system scores $s_1$
on a small schema and $s_2$ on a large one, with the same model. If you assume the
generation factor stays the same,

$$ \frac{R_{\text{large}}}{R_{\text{small}}} \approx \frac{s_2}{s_1} $$ (eq:gap-attribution)

This puts the whole gap down to schema recall. That is an upper limit on how much
of the gap you can blame on recall. Large schemas also have harder questions and
more SQL *dialects* (slightly different versions of the language). But it tells
you where to look first. And it predicts something you can check: **giving the
model the correct ("gold") schema should close most of the gap.** If it does,
your engineering target is the retriever. If it does not, your target is the
generator.

## 7. Internal Mechanics

```mermaid {#fig:structured-retrieval caption="One question, three sources, and the decision that separates them. The left branch never embeds the data — the vector index retrieves SCHEMA, and eq:schema-recall-hard-ceiling makes that step a hard ceiling on everything downstream. The execution arrow is free observability (eq:execution-observability) for syntax and emptiness, and none at all for a query that runs and is wrong."}
flowchart TB
    Q["question"] --> K{"does the source have<br/>a query language?"}
    K -->|"yes: warehouse"| SC["retrieve SCHEMA<br/>tables, columns, values"]
    SC --> GEN["generate SQL"]
    GEN --> EX["EXECUTE"]
    EX -->|"syntax / empty:<br/>observable, retry"| GEN
    EX -->|"rows"| ANS["answer"]
    K -->|"no: table in a PDF"| TR["index row + header,<br/>send whole table"]
    TR --> V[("vector index")]
    K -->|"no: page is an image"| IM{"caption it,<br/>or embed the page?"}
    IM -->|"caption"| V
    IM -->|"embed the page<br/>(cite:faysse2025colpali)"| VI[("visual index")]
    V --> ANS
    VI --> ANS
```

### 7.1 What to retrieve as "schema"

Bare column names are the weakest possible representation, and the most common.
Here are better ones, in order of rising recall at a fixed $k$. Improving recall
at fixed k is, as {{sec:9-practical-example}} shows, the only direction that does
not pay the distractor penalty:

1. **Column name.** `cust_rev_ytd`. Almost impossible to read.
2. **Name plus description.** This is the single most valuable addition. It is a
   documentation job, not a machine-learning one.
3. **Name, description and sample values.** This answers questions a description
   does not. For example: is `status` stored as `'A'`/`'I'` or as
   `'active'`/`'inactive'`? {{cite:li2023bird}} exists largely because of this.
4. **Plus foreign keys.** A *foreign key* is a column that links one table to
   another. With it, retrieving one column also pulls in what it joins to. Joins
   are where generated SQL fails, and the join column is often not mentioned in
   the question at all.

### 7.2 Hierarchical schema selection

Retrieve *tables* first, then columns inside the chosen tables. This is
{{ch:rag-advanced-retrieval}}'s parent–child idea at a different level, and it
helps for the same reason. A table name is a better match for a broad question
than any single column. And it shrinks the list of candidates before the costly
decision. It is like finding the right shelf in a library before looking for the
book.

### 7.3 The execution loop

```text
   generate -> execute -> [error?] -> repair -> execute -> ...
                       -> [empty?] -> is that the answer, or a bad filter?
                       -> [rows]   -> is this what was asked? UNOBSERVABLE
```

Two rules from {{ch:rag-agentic}} apply directly. **Limit the loop**: three
repair attempts, then *abstain* (decline to answer). And **stop on a signal you
can check**: "the query ran" can be checked; "the model is satisfied" cannot.

One rule is special to SQL, and it is about security, not quality: **run the
query on a read-only connection, with a row limit and a statement timeout.** A
generated query is untrusted input that you are about to run against a real
database. It could, in principle, delete things. {{part:26}} covers this
properly.

### 7.4 Documents that are pictures

The usual pipeline is {{ch:rag-ingestion}}'s. First OCR (optical character
recognition, which reads text out of an image). Then rebuild the layout, pull out
the tables, and chunk the text. {{eq:table-recoverability}} says a lot is lost
along the way. The loss is concentrated in tables and figures — the parts most
worth retrieving.

{{cite:faysse2025colpali}} turns this upside down: **embed the page image
directly.** It uses a *vision-language model* (a model that understands both
pictures and text) and matches with *late interaction*
({{cite:khattab2020colbert}}), which compares many small pieces of the query and
the page instead of one summary vector each. No OCR, no layout rebuilding, no
table extraction — and so none of their failures. The costs are storage (late
interaction keeps many vectors per page, {{ch:emb-reranking}}), a heavier
encoder, and losing the plain text you might have wanted for other uses.

**The argument is sharper than "it scores better".** {{ch:rag-ingestion}} treated
parsing loss as something to measure and keep small. This says the parser is a
*choice*. On a set of documents where the parser is what fails, removing it is
an option. {{part:13}} covers the encoders. The retrieval question belongs here.

## 8. Implementation

```python {tier=A name=rows-versus-queries}
"""Serialising rows and embedding them: what it can do, and what it cannot.

The reflex when structured data enters a RAG system is to make it look like the
data the system already handles -- serialise each row to a sentence, embed it,
put it in the vector index. This listing measures what that reflex costs, across
the three query shapes a table actually receives.

Two results are exact rather than empirical. A numeric predicate cannot be
answered by similarity because embeddings do not represent magnitude ORDER
(ch:rag-indexing, eq:no-order-in-embedding). An aggregate cannot be answered by
top-k at all, for the same reason ch:rag-graph's global questions cannot
(eq:aggregate-unreachable) -- except that here the gap is not approximate, and
there is no community-summary trick, because the answer requires arithmetic over
every qualifying row.
"""
import numpy as np

rng = np.random.default_rng(41)

N_ROW, DIM = 6000, 48
N_REGION = 8
N_QUERY = 500
BUDGET = 40                       # rows that fit in the context window


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


region_vec = unit(rng.normal(size=(N_REGION, DIM)))
name_vec = unit(rng.normal(size=(N_ROW, DIM)))
row_region = rng.integers(0, N_REGION, size=N_ROW)
revenue = rng.lognormal(mean=13.0, sigma=1.1, size=N_ROW)

# A serialised row: "Acme Ltd, region EMEA, revenue 1,240,000". The embedding
# carries the name strongly and the region well. The NUMBER contributes a
# direction with no ordering in it -- 1,240,000 and 980,000 are two unrelated
# token sequences as far as the encoder is concerned, which is the whole problem.
rev_token = unit(rng.normal(size=(N_ROW, DIM)))
row_vec = unit(0.75 * name_vec + 0.50 * region_vec[row_region] + 0.18 * rev_token)

THRESHOLD = np.quantile(revenue, 0.80)


def entity_lookup():
    """'Tell me about Acme Ltd.' -- the query shape vector search is built for."""
    hits = 0
    for _ in range(N_QUERY):
        i = int(rng.integers(0, N_ROW))
        q = unit(name_vec[i] + 0.3 * region_vec[row_region[i]]
                 + rng.normal(scale=0.25, size=DIM))
        top = np.argpartition(-(row_vec @ q), BUDGET)[:BUDGET]
        hits += int(i in top)
    return hits / N_QUERY


def numeric_filter():
    """'Which EMEA accounts bill more than the 80th percentile?' -- a predicate
    with an exact answer set. Report recall of that set at the same budget."""
    rec, prec = [], []
    for _ in range(N_QUERY):
        r = int(rng.integers(0, N_REGION))
        target = np.where((row_region == r) & (revenue > THRESHOLD))[0]
        if len(target) == 0:
            continue
        q = unit(region_vec[r] + 0.35 * rng.normal(size=DIM))
        top = np.argpartition(-(row_vec @ q), BUDGET)[:BUDGET]
        got = np.intersect1d(top, target)
        rec.append(len(got) / len(target))
        prec.append(len(got) / BUDGET)
    return float(np.mean(rec)), float(np.mean(prec))


def aggregate(budget):
    """'What is total EMEA revenue?' -- the model can only add up what it sees
    (eq:aggregate-error)."""
    err = []
    for _ in range(N_QUERY):
        r = int(rng.integers(0, N_REGION))
        target = np.where(row_region == r)[0]
        truth = revenue[target].sum()
        q = unit(region_vec[r] + 0.35 * rng.normal(size=DIM))
        top = np.argpartition(-(row_vec @ q), budget)[:budget]
        seen = top[row_region[top] == r]
        err.append(abs(revenue[seen].sum() - truth) / truth)
    return float(np.mean(err))


print(f"{N_ROW:,} rows across {N_REGION} regions; {BUDGET} rows fit in context\n")

print(f"entity lookup   -- recall@{BUDGET}: {entity_lookup():.3f}")
rec, prec = numeric_filter()
print(f"numeric filter  -- recall@{BUDGET}: {rec:.3f}   precision: {prec:.3f}")
print(f"                   (SQL: recall 1.000, precision 1.000)\n")

print(f"{'aggregate: rows retrieved':>26}{'mean relative error':>22}")
print("-" * 48)
for b in (40, 100, 400, 1000, 3000):
    print(f"{b:>26}{aggregate(b):>22.3f}")

print(f"""
The first line is the case the architecture was designed for, and it works.
Looking up a named entity is a similarity problem, the name dominates the
serialised row's embedding, and recall is high. If every question about your
structured data has this shape, serialise the rows and stop reading.

The second line is where it stops working, and the reason is exact rather than
statistical. "Revenue above the 80th percentile" is a predicate over a NUMBER,
and eq:no-order-in-embedding says an embedding does not represent magnitude
order -- 1,240,000 and 980,000 are two unrelated token sequences to the encoder.
So retrieval can find the region and then returns rows drawn essentially at
random with respect to the predicate. SQL answers the same question at recall
1.000 and precision 1.000, by evaluating the predicate, which is what predicates
are for.

The third block is the one to sit with. An aggregate is not a hard retrieval
problem, it is not a retrieval problem: SUM over a set is a function of EVERY
member of that set, so no top-k contains the answer (eq:aggregate-unreachable).
Watch the error fall as the budget grows and notice how it falls -- it only
reaches zero when the budget reaches the size of the whole group. That is not a
retrieval system converging. That is a retrieval system slowly turning into a
full table scan, at LLM prices, to compute something a database does in a
millisecond.

Note what this rules out. ch:rag-graph answered its global questions with
pre-computed community summaries, and there is no equivalent here: you cannot
pre-summarise "total revenue by region" without knowing which aggregate will be
asked, and there are combinatorially many (eq:aggregate-combinatorics). The
answer is not a better index. The answer is to stop indexing the data and start
generating queries against it.""")
```

If the answer is to generate queries, the retrieval problem moves to the schema.
The second listing measures what happens there.

```python {tier=A name=schema-retrieval-bottleneck}
"""Where text-to-SQL actually fails: retrieving the schema, not writing the SQL.

If structured data is queried rather than embedded, the retrieval problem does
not disappear -- it moves. Something has to decide WHICH tables and columns go
into the prompt, because a warehouse schema does not fit in a context window.
That decision is a text retrieval problem, and it is the one the benchmarks
punish.

It has a shape this book has met repeatedly, with one difference that makes it
harsher: BOTH failure modes are total. A column that is not retrieved cannot be
referenced, so the query is unwritable no matter how good the model is
(eq:schema-recall-hard-ceiling). A column that is retrieved and irrelevant is a
distractor, and ch:llm-function-calling's eq:max-distractor says selection
accuracy falls as they accumulate.

This listing sweeps schema size against retrieval budget and locates the
optimum -- and shows what happens to it as the schema grows from a tutorial
database to an enterprise warehouse.
"""
import numpy as np

rng = np.random.default_rng(67)

N_QUERY = 4000
P_SQL_CLEAN = 0.93          # chance of correct SQL given exactly the right columns
DISTRACTOR_HALFLIFE = 120   # distractors that halve the model's column selection
SIGMA = 0.50                # schema-retriever noise; lower is a better retriever


def trial(n_col, k):
    """One question needing 2-5 columns, against a schema of n_col columns.

    The retriever scores every column: a needed column gets signal 1 plus noise,
    an irrelevant one gets noise alone. SIGMA is therefore exactly 'how good is
    the schema retriever', which is the quantity worth improving.
    """
    recalls, ends = [], []
    kk = min(k, n_col)
    for _ in range(N_QUERY):
        n_need = min(int(rng.integers(2, 6)), n_col)
        score = rng.normal(scale=SIGMA, size=n_col)
        score[:n_need] += 1.0                       # the needed columns
        top = np.argpartition(-score, kk - 1)[:kk]
        got = bool((top < n_need).sum() == n_need)
        recalls.append(got)
        # Distractor penalty: retrieved columns that were not needed
        # (eq:max-distractor). It only matters if the needed ones arrived.
        p_sql = P_SQL_CLEAN * 0.5 ** (max(kk - n_need, 0) / DISTRACTOR_HALFLIFE)
        ends.append(got * p_sql)
    return float(np.mean(recalls)), float(np.mean(ends))


print(f"columns needed per question: 2-5; P(correct SQL | exact schema) = "
      f"{P_SQL_CLEAN}\nschema-retriever noise sigma = {SIGMA}; distractor "
      f"half-life {DISTRACTOR_HALFLIFE} irrelevant columns\n")

BUDGETS = (10, 25, 50, 100, 250, 600)
print(f"{'schema':>9}{'':>3}" + "".join(f"{'k=' + str(b):>19}" for b in BUDGETS))
print(f"{'columns':>9}{'':>3}" + "".join(f"{'recall':>10}{'end':>9}" for b in BUDGETS))
print("-" * (12 + 19 * len(BUDGETS)))

SCHEMAS = (25, 120, 600, 3000)
best = {}
for n_col in SCHEMAS:
    cells = [trial(n_col, b) for b in BUDGETS]
    # Budgets above the schema size are the same experiment; report the smallest
    # budget that achieves the best score rather than an arbitrary tie.
    top = max(e for _, e in cells)
    i = min(j for j, (_, e) in enumerate(cells) if e >= top - 1e-9)
    best[n_col] = (min(BUDGETS[i], n_col), cells[i][1])
    print(f"{n_col:>9}{'':>3}" + "".join(f"{r:>10.3f}{e:>9.3f}" for r, e in cells))

print(f"""
Read the recall pairs first. At a 25-column schema -- a tutorial database, and
roughly what a text-to-SQL demo runs on -- almost any budget retrieves every
needed column, so schema retrieval is not a problem and the end-to-end score is
essentially the model's SQL ability. This is the regime in which text-to-SQL
looks solved.

Now follow one budget down the column as the schema grows. The same k that was
sufficient at 25 columns recalls a fraction of what is needed at 3,000, and the
failure is UNRECOVERABLE: a column that is not in the prompt cannot appear in the
query, so no amount of model quality repairs it (eq:schema-recall-hard-ceiling).
This is the mechanism behind the benchmark collapse -- solved-looking accuracy on
small schemas, and something very different on an enterprise warehouse.

The obvious fix is a bigger budget, and the end-to-end columns show why it only
half works. Raising k raises recall and simultaneously fills the prompt with
irrelevant columns, and eq:max-distractor makes the model's column selection
worse as they accumulate. Both failure modes are TOTAL here -- a missing column
makes the query unwritable, a wrong column makes it wrong -- so the product has
an interior maximum well below either factor alone. At 600 columns the best
budget recalls the full column set only 57% of the time, and widening it further
LOWERS the end-to-end score.

Best budget and best achievable score, by schema size:
""" + "\n".join(f"    {n:>5} columns:  k = {best[n][0]:>3}   end-to-end "
                f"{best[n][1]:.3f}" for n in SCHEMAS) + f"""

The optimum budget rises with schema size and then stops rising, because the
distractor penalty catches up. The score at the optimum falls by a factor of
{best[25][1] / best[3000][1]:.0f} from the tutorial database to the warehouse --
with the SAME model, the same SQL ability, and the same retriever. Nothing about
the language modelling changed. The schema got bigger.

That is the mechanism behind the published benchmark gap: solved-looking
execution accuracy on small cross-domain schemas, materially lower on large
realistic ones, and far lower again on enterprise workflows
(cite:yu2018spider, cite:li2023bird, cite:lei2025spider2). Read those three
numbers as a measurement of schema retrieval, not of SQL generation.

The engineering conclusion is not "retrieve more columns". It is to make the
retrieval better rather than bigger: column descriptions and value samples rather
than bare names, hierarchical selection that picks tables before columns, and
foreign-key expansion so that retrieving one column pulls in the ones it joins
to. Every one of those raises recall at a FIXED k, which is the only direction
that does not pay the distractor penalty.""")
```

## 9. Practical Example

**Rows against queries.** Looking up a single thing (an *entity*) works: recall
**0.910** with a budget of 40 rows. If every question your users ask looks like
that — "tell me about this customer" — then putting serialised rows in a vector
index is a reasonable design. The rest of this section does not apply to you.

**The numeric condition does not work, and the failure is built in.** Recall
**0.041**, precision **0.153**, against SQL's 1.000 and 1.000.
{{eq:predicate-unrepresentable}}: the encoder has no sense of which number is
bigger. So retrieval finds the right *area*, then returns rows at their base rate
with respect to the threshold. Measured precision is 0.153 against a base rate
of 0.20. In other words, **the retriever adds nothing on the condition**.

**The aggregate is the one to think hard about.** Relative error is **0.958** at
40 rows, **0.400** at 1,000, and still **0.090** at 3,000 — which is half the
table. {{eq:aggregate-error}} predicted at least 0.947 at a 40-row budget, and
the measurement gives 0.958.

Notice *how* the error falls. It falls only as the budget nears the size of the
whole matching group. **That is not a retrieval system getting better. It is a
retrieval system turning into a full table scan**, at LLM prices, to compute
something the database does in a millisecond. And {{eq:aggregate-combinatorics}}
blocks the escape route that worked in {{ch:rag-graph}}: you cannot summarise
the aggregate in advance without knowing which one will be asked.

> **IMPORTANT:** The conclusion is not "vector search is bad at tables". It is
> that **"how do I embed this?" was the wrong question.** Structured data has a
> query engine, and retrieval means writing a query for it. That decision also
> settles the problems {{ch:rag-why}} raised about freshness, permissions and
> auditing, because the database has already solved them.

**And then the problem moves.** The second listing shows where it lands. With a
**25-column** schema, any sensible budget catches every needed column. The
end-to-end score is then basically the model's SQL skill: **0.821**. With **3,000
columns**, the best score you can reach is **0.084**. That is a drop by a factor
of **ten**, with the same model, the same SQL skill, and the same retriever.
**Nothing about the language model changed. The schema just got bigger.**

The trade-off is sharp because both failures are total. At 600 columns, the best
budget catches the full set of needed columns only **57%** of the time. Yet
widening the budget *lowers* the end-to-end score. That is
{{eq:schema-budget-optimum}}'s peak in the middle. Both trends in
{{eq:schema-scaling}} show up in the same table. The best budget rises (25 → 50 →
100 → 100), while the score at that best budget falls (0.821 → 0.618 → 0.304 →
0.084).

**This is the mechanism behind the slide in published benchmark scores.** Systems
score in the nineties on small schemas from many subjects ({{cite:yu2018spider}}),
clearly lower on large realistic ones ({{cite:li2023bird}}), and far lower on
company-scale workflows ({{cite:lei2025spider2}}). On this account, those numbers
mostly report schema recall. {{eq:gap-attribution}} makes that checkable: give the
model the gold schema and see how much of the gap closes.

**That sets the engineering target.** It is not "retrieve more columns" — that
path hits a ceiling and then goes backwards. **Retrieve better at a fixed $k$.**
Use column descriptions and sample values instead of bare names. Choose tables
before columns. Follow foreign keys so a retrieved column brings what it joins
to. These are the only improvements that do not pay the distractor penalty. And
the first of them is a documentation job, not a machine-learning one.

## 10. Production Considerations

**Ask whether the source has a query language before you design anything.** That
one decision shapes every other decision in this chapter.

**Never put serialised rows in a vector index to answer analysis questions.**
{{eq:aggregate-unreachable}} is not a quality problem you can tune away.

**Write column descriptions.** This is the highest-return work in a text-to-SQL
system, and it is documentation, not modelling.

**Store sample values with the schema.** This is {{cite:li2023bird}}'s central
finding. The model needs to know that `status` is `'A'`/`'I'`, and no description
reliably tells it.

**Retrieve tables before columns**, and follow foreign keys outward.

**Measure schema recall separately** from execution accuracy
({{eq:text-to-sql-factored}}). Tune $k$ against the end-to-end result, not
against recall alone.

**Run queries read-only, with a row limit and a statement timeout.** A generated
query is untrusted input ({{part:26}}).

**Always log the generated SQL.** It is the only record that lets you debug a
wrong answer. And it is the one thing a text RAG system cannot give you.

**Show the query to the user** for anything important. What you can see from
running a query stops at "it ran". A person reading the `WHERE` clause is the only
check on the zero in {{eq:execution-observability}}.

**For tables in documents: index the row with its header, and send the whole
table.** {{eq:table-representations}}.

**Measure how much table content your parser loses before building around it**
({{eq:table-recoverability}}). If the loss is severe, visual retrieval
({{cite:faysse2025colpali}}) is a real option, not an exotic one.

## 11. Common Mistakes

**Embedding serialised rows and expecting analysis.** The chapter's headline
mistake.

**Using retrieval for a numeric condition.** {{eq:predicate-unrepresentable}}.

**Putting the whole schema in the prompt.** Fine at 25 columns, impossible at
3,000. And when it fails, the schema is cut off silently (*truncated*).

**Maximising schema recall** instead of the end-to-end result.

**Using bare column names as the schema representation.**

**Treating "it ran" as "it is correct".** The third term of
{{eq:execution-observability}} is zero.

**Indexing table rows without their headers.** These are the purest orphan chunks
in the book ({{ch:rag-advanced-retrieval}}).

**Captioning images and throwing the image away.** Then anything the caption
writer missed is gone for good. This is {{ch:rag-ingestion}}'s ingestion loss with
a different parser.

## 12. Failure Modes

**Silent underestimate.** An aggregate computed from retrieved rows is *always*
too low, never too high, and it looks believable. This is the most dangerous
failure here, because nothing in the output hints at it. Detect it by asking a
question whose true answer you already know.

**Missing join column.** The question does not mention it, so schema retrieval
does not fetch it, so the query cannot be written.
{{eq:schema-recall-hard-ceiling}}. Detect it by logging which needed columns
were missing from the prompt.

**Value format mismatch.** `WHERE status = 'active'` runs against a column that
stores `'A'`. It returns zero rows. That reads as "no results found", and the
user believes it.

**Ambiguous column clash.** Two tables both have `id` or `amount`. The model picks
the wrong one, and the query runs perfectly.

**The repair loop settling on a wrong query.** Each repair fixes the reported
error, but none fixes the meaning. Symptom: a high rate of queries that run, but
low answer accuracy. That is {{eq:execution-observability}} exactly.

**A table row retrieved without context.** `EMEA | 1,240,000 | 18%` reaches the
generator, which invents believable column names for it.

**Schema drift.** A column is renamed, the index is out of date, and every query
touching that column fails. This is {{ch:rag-indexing}}'s {{eq:index-staleness}},
but with a hard failure instead of a soft one.

## 13. Alternatives

| Alternative | What it trades | When it wins |
|---|---|---|
| Serialised rows in a vector index | aggregates, predicates | entity lookup only |
| Text-to-SQL | schema-retrieval risk, security surface | analytical questions over a warehouse |
| Pre-built semantic layer / metrics store | flexibility | a stable, known set of business questions |
| Pre-computed aggregate summaries | arbitrary questions ({{eq:aggregate-combinatorics}}) | a small, fixed set of aggregates |
| Row-with-header chunks | exact computation | tables inside documents, where there is no engine |
| Visual page retrieval ({{cite:faysse2025colpali}}) | storage, text availability | scanned or layout-heavy corpora |
| Hand-written query tools ({{ch:llm-function-calling}}) | coverage | high-stakes questions where a wrong `WHERE` is unacceptable |

**The last row is under-used and deserves the spotlight.** Suppose you have a
limited set of important questions. Then five hand-written queries with fill-in
parameters, offered to the model as tools, beat a text-to-SQL system on every
measure that matters: correctness, speed, security and auditability. Generated
SQL is worth its risk only when the range of questions is truly open. Most
internal analysis question ranges are not.

## 14. Evaluation

**Evaluate by query shape**: lookup, filter, aggregate, join, multi-step. A
single score over a mix hides the fact that one shape might be at zero.

**Report schema recall and generation accuracy separately.**
{{eq:text-to-sql-factored}}. The gold-schema experiment
({{eq:gap-attribution}}) tells you which one to work on.

**Use execution accuracy, not string match.** Many different queries can be
correct, so compare the results they return, not their text.
{{cite:yu2018spider}} moved the field on this.

**Test on a schema the size of yours.** A system checked on 30 columns tells you
nothing about 3,000. That is the whole second half of this chapter.

**Include questions that cannot be answered.** A system that always writes SQL
will write SQL even for a question the schema cannot answer.

**For tables in documents, measure retrieval by table and by cell.** Finding the
right table and reading the wrong cell are different failures.

**Measure parser loss before comparing pipelines** ({{eq:table-recoverability}}).
A comparison with visual retrieval only means something against a measured text
baseline.

## 15. Advanced Concepts

**The semantic layer as retrieval.** {{maturity:MATURE}} A *metrics layer*
defines `revenue` once, in one agreed place. The model then writes requests for
*metrics* instead of raw SQL. This shrinks the schema-retrieval problem by an
order of magnitude (about ten times). It also removes the confusion about
definitions that causes most queries that run but are wrong. It is boring and
effective, and rarely discussed in RAG papers because it is not new.

**Value indexes.** {{maturity:EMERGING}} Index the distinct *values* of columns
that have only a few different values (*low-cardinality* columns). Then a
question that mentions "Acme Corp" retrieves the column that contains it. This
attacks {{eq:schema-recall-hard-ceiling}} directly and raises recall at a fixed
$k$.

**Visual document retrieval.** {{maturity:EMERGING}}
{{cite:faysse2025colpali}} makes the parsing stage optional. What matters for this
book is the design lesson. {{ch:rag-ingestion}} treated parsing loss as something
to keep small. This makes it something you can choose not to suffer at all.

**Retrieving images and other media is a question of representation.**
{{maturity:EMERGING}} Whether to embed an image, its caption, or both is the same
choice as {{ch:rag-advanced-retrieval}}'s split between what you index and what
you send — just for a different kind of media. Index the caption and send the
image. Or index the page and send the page. {{part:13}} covers the encoders.

**Text-to-SQL as an agent.** {{maturity:EMERGING}}
{{cite:lei2025spider2}}'s tasks need several queries, in-between results, and
behaviour specific to each SQL dialect. That is {{ch:rag-agentic}}'s loop, with
the lopsided visibility of {{eq:execution-observability}}. It is the reason
company-scale scores stay low even with strong models.

## 16. Connection to Previous Chapters

{{ch:rag-indexing}}'s {{eq:no-order-in-embedding}} is why
{{eq:predicate-unrepresentable}} holds. {{ch:rag-graph}}'s
{{eq:global-aggregate}} is {{eq:aggregate-unreachable}} in a setting where the
stratified escape existed; here it does not.
{{ch:rag-advanced-retrieval}}'s {{eq:contextual-augmentation}} is exactly the
right treatment for table rows, the book's purest orphan chunks.
{{ch:llm-function-calling}}'s {{eq:max-distractor}} sets the upper limit of the
schema budget, and {{ch:llm-structured-output}} is how the generated query comes
out valid. {{ch:rag-agentic}}'s observability argument comes back as
{{eq:execution-observability}}, with the unusual twist of being free for some
failures and impossible for others. {{ch:rag-ingestion}}'s
{{eq:table-recoverability}} is what {{cite:faysse2025colpali}} proposes to avoid
entirely.

## 17. Exercises

1. Prove {{eq:aggregate-unreachable}}. Name the one kind of aggregate for which a
   top-$k$ retrieval *can* be exact.
2. Derive {{eq:aggregate-error}}. Use it to compute the budget needed for 5%
   accuracy on a 750-row group.
3. In `rows-versus-queries`, replace the naive sum with the scaled estimator
   $\frac{M}{k}\sum$. Does the error improve? What does the estimator need that
   you do not have?
4. Raise `THRESHOLD` to the 99th percentile. Does the numeric filter get better or
   worse, and why?
5. In `schema-retrieval-bottleneck`, halve `SIGMA`, which gives a better schema
   retriever. How much of the 3,000-column collapse does it win back?
6. Sweep `DISTRACTOR_HALFLIFE` from 40 to 400. At what value does "show the whole
   schema" become the best choice at 600 columns?
7. Use {{eq:schema-first-order}} on the measured recall curve to predict $k^{*}$
   at 600 columns. Compare it with the table.
8. Design the gold-schema experiment of {{eq:gap-attribution}} for a real system.
   What exactly do you keep fixed?

## 18. Interview Questions

1. Why can a vector database not answer "what was total revenue last quarter"?
2. Why does embedding a serialised row fail on numeric filters?
3. What is schema retrieval, and why is it the bottleneck?
4. Why does showing more of the schema eventually make text-to-SQL worse?
5. Text-to-SQL scores in the nineties on one benchmark and far lower on another.
   Explain why.
6. How would you represent a table found inside a PDF for retrieval?
7. What does running a generated query tell you, and what does it not tell you?
8. When would you hand-write query tools instead of generating SQL?
9. Your SQL agent has 95% execution success and 60% answer accuracy. Diagnose
   the problem.
10. When is embedding page images better than parsing them?

## 19. Research Questions

1. {{eq:schema-first-order}} gives $k^{*}$ from a recall curve and a distractor
   half-life. Can the half-life be measured cheaply for each model, so the budget
   is calculated instead of tuned by trial and error?
2. Errors of meaning in generated SQL cannot be seen
   ({{eq:execution-observability}}). Is there a cheap consistency check — such as
   the number of result rows, whether the units make sense, or agreement between
   queries — that wins back some observability?
3. Value indexes raise recall at a fixed $k$. What is the right index for
   high-cardinality columns, where indexing every value is impractical?
4. Visual retrieval avoids parsing loss but pays in storage. Where is the
   crossover point, as a function of how complex the documents' layouts are?
5. Aggregates cannot be reached by retrieval but are trivial with a query. Is
   there an in-between representation — *sketches* (compact summaries) or
   pre-aggregated *cubes* — that makes a useful subset reachable without the
   explosion in {{eq:aggregate-combinatorics}}?

## 20. Chapter Summary

**The question is not "how do I embed this?" but "does this have a query
language?"** For the most valuable structured data the answer is yes. That changes
the design, not just the tuning.

**Two results are exact.** First, similarity search cannot check a numeric
condition, because {{eq:no-order-in-embedding}} gives embeddings no sense of
which number is bigger. Measured recall **0.041**, precision **0.153**, against
SQL's 1.000. Second, top-$k$ retrieval cannot answer an aggregate at all
({{eq:aggregate-unreachable}}), because an aggregate depends on every matching
row. The error is **0.958** at a 40-row budget, and still **0.090** at 3,000
rows. The error falls only as the budget nears the whole group. So the system is
not improving — **it is turning into a table scan at LLM prices.**
{{ch:rag-graph}}'s stratified-summary escape does not work here, because
{{eq:aggregate-combinatorics}} makes pre-computing impossible.

**So retrieval becomes query generation, and the retrieval problem moves to the
schema.** {{eq:text-to-sql-factored}} splits accuracy into schema recall times
generation accuracy. {{eq:schema-recall-hard-ceiling}} makes the first a hard
ceiling: a column that was never shown cannot appear in the query, whatever the
model.

**Both schema failures are total, so the budget has a sharp best point in the
middle.** Measured: end-to-end **0.821** at 25 columns and **0.084** at 3,000 —
a factor of ten, with the model, its SQL skill and the retriever all kept the
same. The best budget rises (25 → 100) while the score at that best budget falls,
exactly as {{eq:schema-scaling}} says. **This is the mechanism behind the gap in
published benchmarks**, and {{eq:gap-attribution}} makes it testable.

**The fix is better retrieval at fixed $k$, not more columns.** Use descriptions,
sample values, tables-then-columns selection, and foreign-key expansion. Widening
the budget hits a ceiling and then goes backwards.

**Running the query gives you free observability, but only partly.** Syntax
errors and empty results show up without a grader — the thing {{ch:rag-agentic}}
showed carries the weight. Queries that are wrong in meaning do not show up at
all ({{eq:execution-observability}}). That is why "it ran" is not an accuracy
measure. It is also why you must log the generated SQL and, for anything
important, show it to the user.

**For tables inside documents, use {{ch:rag-advanced-retrieval}}'s rule:**
index the row with its header, and send the table. A bare table row is the purest
orphan chunk in the book.

**And for pages that are pictures, the newest argument is the sharpest**
({{cite:faysse2025colpali}}). If the parser is what destroys the tables, removing
the parser is a real option. {{ch:rag-ingestion}} treated parsing loss as
something to keep small. It is also something you can choose not to suffer.

## 21. Further Reading

Start with {{cite:yu2018spider}}. It frames working across many different schemas
as the problem to measure, and it makes execution accuracy the right metric.
Read {{cite:li2023bird}} next. It shows why the values inside columns matter as
much as the schema — the finding behind this chapter's advice to store sample
values.
{{cite:lei2025spider2}} shows what happens at company scale. Read its headline
gap against {{eq:text-to-sql-factored}}, not as a statement about SQL skill.
{{cite:faysse2025colpali}} covers visual document retrieval. Pair it with
{{cite:khattab2020colbert}} for the late-interaction machinery it uses, and the
storage cost that comes with it.
{{cite:liu2023lost}} explains why a large retrieved schema is not free.
{{cite:gao2023ragsurvey}} shows where structured and multimodal retrieval sit in
the standard map of the field. See {{part:13}} for the encoders, and
{{ch:aids-text-to-sql}} for text-to-SQL as a data-science workflow rather than a
retrieval problem.
