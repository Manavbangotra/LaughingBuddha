---
id: py-pandas
number: 17
part: II
tier: focused
status: reviewed
requires: [py-numpy]
provides: [dataframe, series-term, index-alignment, missing-data,
           split-apply-combine, join-cardinality, tidy-data]
citations: [mckinney2010]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what a DataFrame adds to an array. Say when that extra structure is
   worth what it costs.
2. Use the index on purpose. Explain how alignment prevents one kind of bug
   while causing another.
3. Pick rows and columns correctly with `.loc` and `.iloc`. Explain why chained
   indexing is unreliable.
4. Handle missing data. Tell apart the three different things `NaN` can mean.
5. Use split-apply-combine to answer questions that need totals or averages per
   group.
6. Join tables safely. Check how many rows match on each side, instead of
   assuming it.
7. Reshape data between wide and long form. Say which form each tool wants.
8. Recognise when pandas is the wrong tool for the job.

## 2. Why This Matters

Most real data is not a neat grid of numbers that all have the same type. It
comes as a table. That table has a date column, a column of categories (like
city names), three numeric columns, and missing values scattered through it.
An array cannot hold that mix. A DataFrame can {{cite:mckinney2010}}.

Here is how the effort on a real machine-learning project usually splits. The
modelling is a small part of the work. Preparing the data is most of it. That
preparation happens in pandas. It is also where the most harmful errors creep
in, because those errors are silent. A model that crashes gets fixed. A model
trained on a table whose row count quietly doubled during a join gets
deployed.

In plain words: a loud error is a nuisance, but a silent one ends up in
production.

Three specific dangers come up again and again, and this chapter is built
around them.

- **Alignment.** Pandas matches rows by their index labels, not by their
  position. This prevents mismatched joins. It also produces surprising `NaN`s
  ("not a number", pandas' marker for a missing value).
- **Chained indexing.** This may hand you a *view* (a window onto the original
  data) or a *copy* (a separate duplicate). Which one you get depends on how the
  data sits in memory, which you cannot see. So an assignment through it may or
  may not actually change your table.
- **Join cardinality.** *Cardinality* here means how many rows match each key
  on each side. People assume it instead of checking it. A many-to-many join
  that you believed was one-to-one quietly multiplies your rows. Every total
  and average you compute afterwards is then wrong.

## 3. Prerequisites

You need {{ch:py-numpy}} for arrays, dtypes (data types), views and
vectorisation. A DataFrame column is backed by an array, so it inherits all of
that. You also need {{ch:py-fundamentals}} for mutability and truthiness. Those
ideas come back here, as `SettingWithCopyWarning` and as the confusing
behaviour of `NaN`.

## 4. Intuitive Explanation

### 4.1 A DataFrame is a dictionary of aligned arrays

A {{term:dataframe}} is a set of columns. Each column is a
{{term:series-term}} — a one-dimensional array with a label on every element.
All the columns share one index, the list of row labels.

```text
        index    age(int64)   city(object)   score(float64)
          0          25          london          0.82
          1          40          leeds            NaN
          2          35          london          0.91
                     ▲              ▲               ▲
              one array       one array       one array
                    all sharing the same index
```

Compared with a 2-D array, two differences follow. Both matter.

**Columns have their own types.** An array has one dtype throughout. In a
DataFrame, `age` can be `int64` (whole numbers) while `city` holds strings.

**Rows and columns have labels.** You write `df["age"]` rather than
`arr[:, 0]`. That is clearer to read. It also keeps working if someone
reorders the columns.

The price is overhead: extra memory and extra time. For purely numeric work on
a matrix of fixed size, an array is faster and leaner. Use a DataFrame when the
labels and the mixed types carry real information.

### 4.2 The index is not a row number

The most common misunderstanding is that the index is a position. It is not.
It is a **label**. Before pandas combines two pieces of data, it uses these
labels to line them up.

```python {tier=C name=alignment-intro}
a = pd.Series([1, 2, 3], index=["x", "y", "z"])
b = pd.Series([10, 20, 30], index=["z", "y", "x"])
a + b        # x:31, y:22, z:13  — matched by LABEL, not position
```

This is genuinely useful. It means you cannot accidentally add January's
revenue to February's costs just because the rows came in a different order.
Pandas lines up "January" with "January".

It is also the biggest source of confusion in pandas. When the two indexes do
not fully overlap, the result has `NaN` for every label that appears in one
and not in the other. Think of matching two class registers by student name.
Anyone who is on only one register gets a blank in the combined list.

### 4.3 Split-apply-combine

Most questions about totals or averages have the same shape. You split the
data into groups, compute something for each group, then combine the results.

```python {tier=C name=groupby-intro}
df.groupby("city")["score"].mean()
```

This splits the data by city, takes the mean score in each city, and returns
one row per city. Once you see the {{term:split-apply-combine}} pattern, many
analysis questions become a single line of code.

### 4.4 Wide and long

You can lay out the same data in two ways:

```text
wide:                          long (tidy):
  city    2023   2024            city    year   value
  london   10     12             london  2023     10
  leeds     8      9             london  2024     12
                                 leeds   2023      8
                                 leeds   2024      9
```

Wide form is compact and easy to read. Long form — also called
{{term:tidy-data}} — has one row per observation and one column per variable.
Long form is what most tools expect: plotting libraries, statistical models,
and database tables. You convert between the two with `pivot` and `melt`.
Knowing which form a tool wants saves you a lot of confusion.

## 5. Formal Explanation

### 5.1 Selection: `.loc`, `.iloc`, and nothing else

There are exactly two accessors (ways of selecting data) worth using.

- **`.loc[rows, cols]`** — selects by **label**. Slices **include** the end
  point.
- **`.iloc[rows, cols]`** — selects by **integer position**. Slices
  **exclude** the end point, as in ordinary Python.

```python {tier=C name=selection}
df.loc[3, "age"]              # label 3, column "age"
df.loc[1:3]                   # labels 1, 2 AND 3 — inclusive
df.iloc[1:3]                  # positions 1, 2 — exclusive
df.loc[df["age"] > 30, ["city", "score"]]     # boolean mask plus columns
```

So `.loc` slices include the end while `.iloc` slices do not. That is a real
inconsistency, and it is on purpose. Imagine slicing dates with the labels
`"2024-01":"2024-03"`. If that left out March, it would be useless. When you
name a range by labels, you expect both ends to be in it.

> WARNING: **Never chain indexing when you assign.** The line
> `df[df.a > 0]["b"] = 1` runs as two separate steps. First it selects rows,
> which creates a temporary object. That temporary may be a view or a copy.
> Then it assigns into the temporary. If the temporary was a copy, the
> assignment lands nowhere and your original table is unchanged. Whether it is
> a view depends on memory layout that you cannot inspect. So the same line can
> work while you test and fail in production. Use a single `.loc` instead:
> `df.loc[df.a > 0, "b"] = 1`. This is what `SettingWithCopyWarning` is warning
> you about. It is the aliasing problem of {{ch:py-fundamentals}} (two names
> that may or may not point at the same object) wearing a different hat.

### 5.2 Missing data

Pandas stores {{term:missing-data}} in different ways depending on the column
type. It uses `NaN` for floats, `NaT` ("not a time") for datetimes, and `None`
or `pd.NA` for object and nullable types.

Two facts surprise people.

First, **`NaN` is not equal to itself**. So `df["x"] == np.nan` never matches
anything. Use `.isna()` instead.

Second, **integer columns cannot hold `NaN`** in the classic dtypes. So when an
integer column has a missing value, pandas quietly converts the whole column to
`float64` (decimal numbers). That is why an ID column sometimes arrives as
`1.0, 2.0, 3.0`.

The nullable dtypes fix this. They are `Int64`, `boolean` and `string` — note
the capital letter in `Int64`. They keep a separate *mask*, a hidden column of
true/false flags saying which values are missing. {{maturity:MATURE}}

The important decision, though, is not about mechanics. It is about meaning:

{#tbl:missing-strategies caption="Strategies for missing data. The right choice depends on why the value is missing, which is a question about the data-generating process rather than about pandas."}

| Strategy | When | Risk |
|---|---|---|
| drop rows | few, and missing at random | bias if not random; data loss |
| drop column | mostly missing | discards a signal |
| fill constant | absence has a meaning | invents data |
| fill mean/median | numeric, missing at random | shrinks variance, distorts correlations |
| forward fill | time series where last value persists | leaks the future if misapplied |
| indicator column | missingness itself is informative | extra dimension |
| model it | the value matters and is predictable | complexity, leakage risk |

A few terms from the table. "Missing at random" means the gaps have nothing to
do with the values themselves. "Forward fill" copies the last known value
down into the gap. "Leaks the future" means a row ends up using information it
could not have had at that time. An "indicator column" is a new yes/no column
that records whether the value was missing.

> IMPORTANT: The most useful question to ask is *why* the value is missing.
> Here are three different cases. A sensor failed. A user chose not to answer a
> question. A field does not apply to this record. Each needs a different
> treatment. An indicator column is often the honest answer, because the mere
> fact that a value is missing often tells you something
> ({{ch:ds-cleaning}}).

### 5.3 Groupby

```python {tier=C name=groupby-forms}
df.groupby("city")["score"].mean()                      # one aggregate
df.groupby("city").agg(n=("score", "size"),             # named aggregates
                       mean=("score", "mean"),
                       worst=("score", "min"))
df.groupby("city")["score"].transform("mean")           # broadcast back
df.groupby("city").filter(lambda g: len(g) >= 10)       # keep whole groups
```

The distinction worth learning is `agg` versus `transform`.

- **`agg` reduces.** You get one row per group.
- **`transform` broadcasts.** You get the same shape as the input, and each row
  carries its group's value.

`transform` is what you want for features that compare a row to its group,
such as "this score minus the mean for this city". That is a common and useful
pattern when you build features for a model ({{ch:ds-feature-eng}}).

By default, `groupby` drops rows whose key is `NaN`. If a missing key means
something, pass `dropna=False`. Losing rows silently at this step is a real
and common error.

### 5.4 Joins

```python {tier=C name=merge}
pd.merge(left, right, on="user_id", how="inner", validate="one_to_one")
```

There are the usual four join types:

- `inner` keeps only keys that appear on both sides.
- `left` keeps all rows from the left table.
- `right` is the mirror image: it keeps all rows from the right table.
- `outer` keeps everything from both.

The most important parameter is the one people leave out. **`validate=`**
checks the {{term:join-cardinality}} — how many rows each key has on each side
— and raises an error if your assumption is wrong. Its options are
`"one_to_one"`, `"one_to_many"`, `"many_to_one"` and `"many_to_many"`.

> WARNING: A many-to-many join that you thought was one-to-one does not fail.
> Within each key it produces the Cartesian product — every left row paired
> with every right row. That multiplies your row count. Every `sum` and `mean`
> you compute afterwards then runs over duplicated rows. The result is wrong by
> a different amount for each group. That is exactly the kind of error that
> slips past a quick sanity check. Always pass `validate=`. Always check
> `len(df)` before and after.

The second habit worth building is `indicator=True`. It adds a column that says
whether each row matched on the left only, the right only, or both. Keys that
fail to match usually point to a problem in the data. You want to know about
it, not have it dropped quietly.

### 5.5 Reshaping

- `melt` — wide to long. Columns become rows.
- `pivot` — long to wide. Each index/column pair must appear only once.
- `pivot_table` — like `pivot`, but it aggregates (for example, averages) any
  duplicate pairs.
- `stack` / `unstack` — move one level of labels between the index and the
  columns.

### 5.6 When pandas is the wrong tool

Pandas runs on a single thread (one CPU core at a time). It holds everything in
memory. It usually needs several times a dataset's size in working memory. Here
is rough guidance:

{#tbl:when-not-pandas caption="Choosing a tabular tool by scale. The boundaries are approximate and hardware-dependent."}

| Data size | Tool |
|---|---|
| < 1 GB | pandas |
| 1-50 GB | Polars, DuckDB, or pandas with chunking and careful dtypes |
| > 50 GB | DuckDB, Spark, or a database |
| Streaming | generators ({{ch:py-fundamentals}}), or a stream processor |

Before you reach for a bigger tool, try two cheap fixes. Use the `category`
dtype for strings that repeat a lot. Downcast numeric columns to smaller types.
These two lines of code commonly cut memory by 5-10× — that is, the same table
takes a fifth to a tenth of the space. {{sec:7-implementation}} measures it.

## 6. Mathematical Foundation

### 6.1 What alignment actually computes

Take two Series with indexes $I_1$ and $I_2$. When you combine them with a
binary operation (one that takes two inputs, like `+`), the result is indexed by
the **union** of the two indexes — every label that appears in either:

$$
I_{\text{result}} = I_1 \cup I_2
$$ (eq:alignment-union)

with

$$
r_k = \begin{cases}
f(a_k, b_k) & k \in I_1 \cap I_2 \\
\texttt{NaN} & \text{otherwise}
\end{cases}
$$ (eq:alignment-values)

In plain words: for a label found in both Series, you get a real answer. For a
label found in only one, you get `NaN`.

So the number of non-null results is $\lvert I_1 \cap I_2 \rvert$, the number
of labels the two share. The number of rows is $\lvert I_1 \cup I_2 \rvert$,
the number of labels in either. Suppose two Series you expected to match give
you mostly `NaN`. {{eq:alignment-values}} explains why: they share fewer labels
than you thought.

Duplicate labels make this worse. Say a label appears $p$ times on the left and
$q$ times on the right. Alignment then produces $p \times q$ rows for it. This
is the same multiplication that makes unchecked joins dangerous.

### 6.2 Join cardinality, quantified

Take a join on key $k$. Let $m_L(k)$ be how many times the key appears on the
left, and $m_R(k)$ how many times on the right. The output row count is

$$
N_{\text{out}} = \sum_{k \in K} m_L(k)\, m_R(k)
$$ (eq:join-rows)

In plain words: for each key, multiply its count on the left by its count on
the right, then add up those products over all keys.

The cases:

- **one-to-one**: every $m = 1$, so $N_{\text{out}} = \lvert K \rvert$. You
  get one row per key.
- **one-to-many**: $m_L = 1$, so $N_{\text{out}} = \sum_k m_R(k) = N_R$. You
  get as many rows as the right table has.
- **many-to-many**: the products take over, and $N_{\text{out}}$ can be far
  larger than either input.

Here is a worked case. You join 1,000 users to 1,000 orders on `user_id`.
Suppose 10 users appear twice on each side. Then $N_{\text{out}} = 990 \cdot 1 + 10 \cdot 4 =
1030$. That is thirty extra rows, a 3% inflation. Every mean you compute
afterwards is now weighted wrongly. The error is too small to notice by eye,
but large enough to matter. It is like a shop till that rings up three items
in every hundred twice: you would not spot it on one receipt, but the monthly
accounts would be wrong.

{{eq:join-rows}} is why `validate=` exists. It is also why you should check row
counts around every join.

### 6.3 Memory, and why `category` helps so much

By default, a string column in pandas is an *object array*. That is an array of
**pointers to Python string objects** — exactly the "boxed" layout that
{{ch:py-numpy}} explained is slow. Each pointer takes 8 bytes. Each string
object carries roughly 50 bytes of overhead, plus its characters.

The `category` dtype stores something else. It keeps a small integer code for
each row, plus one copy of each distinct value:

$$
\text{bytes}_{\text{object}} \approx n \cdot (8 + \overline{s} + 49)
\qquad
\text{bytes}_{\text{category}} \approx n \cdot b + u \cdot (\overline{s} + 49)
$$ (eq:category-memory)

Here $n$ is the number of rows, $u$ the number of distinct values,
$\overline{s}$ the average string length, and $b$ the width of the code — 1
byte when $u < 256$.

In plain words: the object version pays for a whole string on every row. The
category version pays for each different string just once, plus a tiny number
per row.

The saving is huge when $u \ll n$, meaning there are far fewer distinct values
than rows. Take a million rows holding ten different city names that average 8
characters. Stored as objects, that is about 65 MB. Stored as a category, it is
about 1 MB. {{sec:7-implementation}} measures it.

The same reasoning covers numbers. A column of small integers stored as
`int64` uses eight times the memory that `int8` would.

## 7. Implementation

```python {tier=A name=pandas-core}
"""Pandas' core mechanics and its three sharpest edges, all demonstrated.
"""
import numpy as np
import pandas as pd

pd.set_option("display.width", 100)
rng = np.random.default_rng(0)

# --- a DataFrame is aligned columns of independent dtypes -------------------
df = pd.DataFrame({
    "user": ["u1", "u2", "u3", "u4", "u5"],
    "age": [25, 40, 35, 50, np.nan],
    "city": ["london", "leeds", "london", "bristol", "leeds"],
    "score": [0.82, np.nan, 0.91, 0.45, 0.77],
})
print(df)
print(f"\ndtypes:\n{df.dtypes}")
print(f"\nage became float64 because it holds a NaN — classic int columns")
print("cannot represent missing values.")
print(f"with the nullable dtype: "
      f"{df['age'].astype('Int64').dtype}  <- capital I, keeps integers")

# --- eq. 17.1: alignment is by LABEL, not position --------------------------
print("\n" + "=" * 66)
print("index alignment")
print("=" * 66)
a = pd.Series([1, 2, 3], index=["x", "y", "z"])
b = pd.Series([10, 20, 30], index=["z", "y", "x"])
print(f"a:\n{a.to_dict()}\nb:\n{b.to_dict()}")
print(f"a + b (matched by label):\n{(a + b).to_dict()}")
print("  x:31 = 1+30, not 1+10. Position was ignored.")

c = pd.Series([1, 2, 3], index=["x", "y", "w"])
print(f"\nwith non-overlapping indexes, a + c:\n{(a + c).to_dict()}")
print(f"  union has {len((a + c))} labels, intersection has "
      f"{len(set(a.index) & set(c.index))} non-null (eq. 17.2)")

# --- chained indexing: the assignment that may go nowhere -------------------
print("\n" + "=" * 66)
print("chained indexing")
print("=" * 66)
work = df.copy()
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    try:
        work[work["age"] > 30]["score"] = 0.0        # chained: two operations
    except Exception as exc:
        print(f"  raised: {type(exc).__name__}")
changed = work.loc[work["age"] > 30, "score"].tolist()
print(f"after chained assignment, scores are {changed}")
print("  The write went into a temporary. The original is untouched.")

work.loc[work["age"] > 30, "score"] = 0.0            # single .loc: correct
print(f"after .loc assignment,     scores are "
      f"{work.loc[work['age'] > 30, 'score'].tolist()}")

# --- missing data ------------------------------------------------------------
print("\n" + "=" * 66)
print("missing data")
print("=" * 66)
print(f"NaN == NaN            : {np.nan == np.nan}   <- never use == for NaN")
print(f"df['score'].isna()    : {df['score'].isna().tolist()}")
print(f"nulls per column      : {df.isna().sum().to_dict()}")

filled_mean = df["score"].fillna(df["score"].mean())
print(f"\noriginal score std    : {df['score'].std():.4f}")
print(f"after mean imputation : {filled_mean.std():.4f}   <- variance shrank")
print("Mean imputation always understates variance and distorts correlations.")

# The indicator-column approach keeps the information that a value was absent.
augmented = df.assign(score_missing=df["score"].isna().astype(int),
                      score=df["score"].fillna(df["score"].median()))
print(f"\nindicator approach keeps the signal:\n"
      f"{augmented[['user', 'score', 'score_missing']].to_string(index=False)}")

# --- split-apply-combine ------------------------------------------------------
print("\n" + "=" * 66)
print("split-apply-combine: agg reduces, transform broadcasts")
print("=" * 66)
agg = df.groupby("city").agg(n=("user", "size"),
                             mean_score=("score", "mean"),
                             max_age=("age", "max"))
print(f"agg (one row per group):\n{agg}")

df2 = df.assign(city_mean=df.groupby("city")["score"].transform("mean"))
df2["vs_city"] = df2["score"] - df2["city_mean"]
print(f"\ntransform (same shape as input — a group-relative feature):")
print(df2[["user", "city", "score", "city_mean", "vs_city"]].to_string(index=False))

# groupby drops NaN keys unless told otherwise.
with_nan = df.assign(city=df["city"].where(df.index != 0))
print(f"\nrows: {len(with_nan)}, "
      f"grouped (default): {with_nan.groupby('city').size().sum()}, "
      f"dropna=False: {with_nan.groupby('city', dropna=False).size().sum()}")
print("  A row silently vanished. Pass dropna=False when a missing key means")
print("  something.")

# --- eq. 17.3: join cardinality ---------------------------------------------
print("\n" + "=" * 66)
print("join cardinality: the silent row explosion")
print("=" * 66)
users = pd.DataFrame({"user_id": [1, 2, 3], "name": ["a", "b", "c"]})
orders = pd.DataFrame({"user_id": [1, 1, 2, 2, 2, 3],
                       "amount": [10, 20, 30, 40, 50, 60]})

one_to_many = users.merge(orders, on="user_id", how="inner",
                          validate="one_to_many")
print(f"users {len(users)} x orders {len(orders)} -> "
      f"{len(one_to_many)} rows (one-to-many, as expected)")

# Now duplicate a user — a realistic data-quality problem.
dirty = pd.concat([users, users.iloc[[1]]], ignore_index=True)
bad = dirty.merge(orders, on="user_id", how="inner")
print(f"\nwith user 2 duplicated in the LEFT table:")
print(f"  rows: {len(bad)} (was {len(one_to_many)}) — eq. 17.3 predicts "
      f"{1*2 + 2*3 + 1*1}")
print(f"  total amount: {bad['amount'].sum()} vs true "
      f"{orders['amount'].sum()}   <- inflated")

try:
    dirty.merge(orders, on="user_id", how="inner", validate="one_to_many")
except pd.errors.MergeError as exc:
    print(f"\nvalidate= catches it: MergeError: {str(exc)[:60]}")

# indicator= surfaces unmatched keys instead of silently dropping them.
partial = pd.DataFrame({"user_id": [1, 99], "tier": ["gold", "silver"]})
checked = users.merge(partial, on="user_id", how="outer", indicator=True)
print(f"\nindicator=True shows what matched:\n"
      f"{checked['_merge'].value_counts().to_dict()}")

# --- reshaping ----------------------------------------------------------------
print("\n" + "=" * 66)
print("wide <-> long")
print("=" * 66)
wide = pd.DataFrame({"city": ["london", "leeds"],
                     "2023": [10, 8], "2024": [12, 9]})
long = wide.melt(id_vars="city", var_name="year", value_name="value")
print(f"wide:\n{wide.to_string(index=False)}")
print(f"\nlong (tidy):\n{long.to_string(index=False)}")
back = long.pivot(index="city", columns="year", values="value").reset_index()
back.columns.name = None
print(f"\nafter the round trip:\n{back.to_string(index=False)}")

# pivot SORTS the index, so the rows come back in a different order. The data
# is identical; a naive .equals() comparison would report otherwise.
naive = back.set_index("city").equals(wide.set_index("city"))
sorted_cmp = (back.set_index("city").sort_index()
              .equals(wide.set_index("city").sort_index()))
print(f"naive .equals()      : {naive}   <- misleading: row order differs")
print(f"compared after sorting: {sorted_cmp}   <- the data is preserved")
assert sorted_cmp
print("pivot returns a sorted index. Comparing frames without accounting for")
print("order is a common way to convince yourself a correct transform is broken.")

# --- eq. 17.4: memory, and what category buys -------------------------------
print("\n" + "=" * 66)
print("memory: dtypes are not a detail")
print("=" * 66)
n = 500_000
big = pd.DataFrame({
    "city": rng.choice(["london", "leeds", "bristol", "cardiff",
                        "manchester"], n),
    "count": rng.integers(0, 100, n),
    "ratio": rng.random(n),
})
before = big.memory_usage(deep=True).sum()

tuned = big.astype({"city": "category", "count": "int8", "ratio": "float32"})
after = tuned.memory_usage(deep=True).sum()

print(f"{'column':<10} {'original':>14} {'optimised':>14}")
for col in big.columns:
    print(f"{col:<10} {big[col].memory_usage(deep=True)/1e6:>12.2f} MB "
          f"{tuned[col].memory_usage(deep=True)/1e6:>12.2f} MB")
print(f"{'total':<10} {before/1e6:>12.2f} MB {after/1e6:>12.2f} MB "
      f"  ({before/after:.1f}x smaller)")
print("\nThe city column dominates: object dtype stores a pointer per row to a")
print("boxed Python string. category stores one small integer per row plus")
print("five strings total (eq. 17.4).")

# Values are unchanged; only the representation differs.
assert (tuned["city"].astype(str) == big["city"]).all()
assert (tuned["count"] == big["count"]).all()
print("...and the values are identical.")
```

## 8. Practical Example

Here is a realistic pipeline that cleans and joins data. It is written so that
the dangerous steps are loud rather than silent: each one checks itself and
fails clearly if something is off.

```python {tier=A name=defensive-pipeline}
"""Cleaning and joining a messy dataset, defensively.

Every step that could silently change the row count or the semantics asserts
what it expects. This is the difference between a pipeline you can trust and a
notebook that produced a number once.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)

# --- deliberately messy inputs ----------------------------------------------
n = 800
events = pd.DataFrame({
    "user_id": rng.integers(1, 200, n),
    "ts": pd.to_datetime("2026-01-01") + pd.to_timedelta(rng.integers(0, 60, n), "D"),
    "amount": np.where(rng.random(n) < 0.06, np.nan, rng.gamma(2, 25, n)),
    "channel": rng.choice(["web", "app", "Web", " app ", None], n,
                          p=[0.4, 0.35, 0.1, 0.1, 0.05]),
})
users = pd.DataFrame({
    "user_id": np.arange(1, 200),
    "segment": rng.choice(["free", "pro", "enterprise"], 199),
})
# A realistic data-quality defect: two duplicated user records.
users = pd.concat([users, users.iloc[[5, 20]]], ignore_index=True)

print(f"events: {len(events)} rows | users: {len(users)} rows")


def check(df, expected_rows=None, name=""):
    """Assert what we believe, loudly."""
    if expected_rows is not None and len(df) != expected_rows:
        raise AssertionError(
            f"{name}: expected {expected_rows} rows, got {len(df)}")
    return df


# --- step 1: normalise the categorical column -------------------------------
before = len(events)
events["channel"] = (events["channel"].str.strip().str.lower())
print(f"\nchannel values after normalising: "
      f"{sorted(events['channel'].dropna().unique())}")
print(f"  'Web' and ' app ' merged into existing categories; "
      f"{events['channel'].isna().sum()} genuinely missing")
check(events, before, "normalise")

# --- step 2: missing amounts — decide deliberately, and record the decision -
missing_amount = events["amount"].isna()
print(f"\n{missing_amount.sum()} rows have a missing amount "
      f"({missing_amount.mean():.1%})")

# Is missingness related to anything? If so, dropping biases the result.
by_channel = events.assign(m=missing_amount).groupby(
    "channel", dropna=False)["m"].mean()
print(f"missing rate by channel:\n{by_channel.round(3).to_dict()}")
print("  Roughly uniform, so dropping is defensible here — but we keep an")
print("  indicator rather than silently discarding the information.")

events["amount_missing"] = missing_amount.astype("int8")
events["amount"] = events["amount"].fillna(events["amount"].median())

# --- step 3: the join, validated --------------------------------------------
print(f"\njoining events to users...")
try:
    events.merge(users, on="user_id", how="left", validate="many_to_one")
except pd.errors.MergeError as exc:
    print(f"  BLOCKED by validate=: {str(exc)[:70]}")
    print("  The users table has duplicate user_id values. Without validate=,")
    print("  this join would have silently inflated the event count.")

dupes = users["user_id"].duplicated().sum()
print(f"  found {dupes} duplicate user rows; de-duplicating")
users_clean = users.drop_duplicates(subset="user_id", keep="first")

joined = events.merge(users_clean, on="user_id", how="left",
                      validate="many_to_one", indicator=True)
check(joined, len(events), "join")
print(f"  joined cleanly: {len(joined)} rows, unchanged")
print(f"  match status: {joined['_merge'].value_counts().to_dict()}")
joined = joined.drop(columns="_merge")

# --- step 4: aggregate --------------------------------------------------------
summary = (joined
           .groupby(["segment", "channel"], dropna=False, observed=True)
           .agg(events=("user_id", "size"),
                users=("user_id", "nunique"),
                revenue=("amount", "sum"),
                mean_amount=("amount", "mean"))
           .round(2)
           .sort_values("revenue", ascending=False))

print(f"\n{summary.head(8)}")

# The aggregate must reconcile with the source — a cheap, powerful check.
assert summary["events"].sum() == len(joined)
assert np.isclose(summary["revenue"].sum(), joined["amount"].sum())
print(f"\nreconciliation: event count and revenue both tie back to the source")

# --- step 5: a group-relative feature, via transform ------------------------
joined["segment_mean"] = joined.groupby("segment")["amount"].transform("mean")
joined["amount_vs_segment"] = joined["amount"] - joined["segment_mean"]
print(f"\ngroup-relative feature (transform keeps the original shape):")
print(joined[["user_id", "segment", "amount", "segment_mean",
              "amount_vs_segment"]].head(4).round(2).to_string(index=False))

# --- step 6: shrink before writing ------------------------------------------
final = joined.astype({"segment": "category", "channel": "category",
                       "amount": "float32", "segment_mean": "float32",
                       "amount_vs_segment": "float32"})
print(f"\nmemory: {joined.memory_usage(deep=True).sum()/1e6:.2f} MB -> "
      f"{final.memory_usage(deep=True).sum()/1e6:.2f} MB")
```

## 9. Common Mistakes

**Chained indexing for assignment.** It may write into a temporary copy. Use
one `.loc`.

**Assuming the index is a row number.** It is a label, and alignment uses it.

**Ignoring `SettingWithCopyWarning`.** It is telling you that your write may
not have happened.

**Joining without `validate=`.** Rows multiply silently, and every total and
average downstream is corrupted.

**Not checking row counts around joins.** It takes one line, and it catches
the previous mistake.

**Comparing to `NaN` with `==`.** It never matches. Use `.isna()`.

**Filling gaps with the mean without thinking.** This shrinks variance (the
spread of the data) and distorts correlations. Consider an indicator column.

**Forgetting `dropna=False` in `groupby`.** Rows with missing keys vanish
without warning.

**Using `apply` where a vectorised operation exists.** `apply` runs a Python
function once per row. That throws away every speed advantage from
{{ch:py-numpy}}. It is often 100× slower — a job that should take one second
takes nearly two minutes.

**`inplace=True`.** It rarely saves memory. It returns `None`, so you cannot
chain further methods onto it. And it is being phased out. Assign the result
to a variable instead.

**Leaving string columns as `object`.** They are often the biggest memory cost.
Switching to `category` is usually a large win.

**Looping with `iterrows`.** It is slow. It also loses dtypes, because it
packs each row into a Series. Use vectorised operations, or `itertuples` if
you really must loop.

## 10. Connection to Previous Chapters

{{ch:py-numpy}} gave you the arrays behind every column, the dtypes that decide
memory use, and the view rules that come back here as
`SettingWithCopyWarning`. {{ch:py-fundamentals}} gave you the mutability and
truthiness rules that make `NaN` handling tricky.

{{ch:math-covariance}} matters for {{sec:5-formal-explanation}}. Filling gaps
with the mean shrinks variance, and so it weakens ("attenuates") correlations.
That is a precise, measurable claim from that chapter, not a vague warning.

Looking ahead within Part II: {{ch:py-visualization}} plots DataFrames
directly. {{ch:py-io-apis-sql}} reads them from files and databases, where
`groupby` and `merge` have exact SQL equivalents.

Beyond Part II: {{part:3}} is this chapter put to work. {{ch:ds-cleaning}}
covers missing data. {{ch:ds-feature-eng}} covers the `transform` pattern.
{{ch:ds-leakage}} explains why fitting an imputer (the thing that fills gaps)
before you split your data leaks information. {{ch:mle-pipelines}} turns the
defensive structure of {{sec:8-practical-example}} into a formal method.

{{cite:mckinney2010}} introduced the DataFrame.

## 11. Exercises

**Beginner**

1. Build a DataFrame from a dict of three columns with different dtypes. Print
   `.dtypes`.
2. Select the rows where a column is above a threshold. Keep only two columns.
3. Explain the difference between `df.loc[1:3]` and `df.iloc[1:3]`.
4. Count the missing values in each column.
5. Group by a categorical column and compute the mean of a numeric one.

**Intermediate**

6. Build two Series whose indexes partly overlap. Predict the result of adding
   them, then check.
7. Show chained assignment failing. Then fix it with `.loc`.
8. Merge two tables where the right one has duplicate keys. Predict the row
   count with {{eq:join-rows}}, then verify it.
9. For each row, compute the difference between its value and its group's
   mean. Use `transform`.
10. Convert a wide table to long and back again. Check that the round trip
    gives you the original.
11. Cut a DataFrame's memory by at least 4× using only dtype changes. Prove the
    values have not changed.

**Advanced**

12. Explain why chained indexing sometimes works and sometimes does not. Use
    the ideas of views and copies from {{ch:py-numpy}}.
13. Use {{eq:category-memory}} to predict the memory saving for a column of
    $10^{6}$ rows with 50 distinct values averaging 12 characters. Then verify
    it.
14. Show with numbers that mean imputation weakens the correlation between two
    variables. Derive the weakening factor as a function of the fraction of
    values that are missing.
15. Write a `safe_merge` wrapper. It should check the expected cardinality and
    row count, and report keys that failed to match on both sides.
16. Explain why `apply` on rows is slow. Then find a case where it is still the
    right choice.

**Implementation**

17. Take a public CSV file that has real problems. Write a cleaning pipeline
    with an assertion (a check that stops the program if false) after every
    step.
18. Write a `profile_dataframe` function. For each column it should report the
    dtype, the fraction of nulls, the number of distinct values, the memory
    used, and a suggested smaller dtype.
19. Build a set of group-relative features using only `transform`: value minus
    group mean, divided by group standard deviation, plus rank within the
    group.
20. Compare `merge` with the matching SQL join on the same data in SQLite
    ({{ch:py-io-apis-sql}}). Compare both correctness and speed.

**Reasoning**

21. Alignment prevents mismatched joins but produces surprising `NaN`s. Was
    making it the default the right decision?
22. You take over a notebook whose reported revenue is 3% higher than the
    finance team's figure. Based on this chapter, what do you check first, and
    why?

## 12. Chapter Summary

A DataFrame is a set of columns of equal length, each with its own type, all
sharing one labelled index. Compared with an array, it adds mixed types and
labels. The cost is overhead. That cost is worth paying when the labels and
types carry information, and not otherwise.

The index is a label, not a position. Pandas lines data up by label before
combining it. When you combine two Series, the result is indexed by the union
of their indexes — every label in either. Wherever a label is missing from one
side, you get `NaN`. That is why Series that only partly overlap produce
surprising nulls.

Use `.loc` for labels and `.iloc` for positions. Never chain indexing when you
assign. The middle step may be a view or a copy, depending on memory layout you
cannot see. So the write may silently go nowhere.

Missing data is not one thing. `NaN` is not equal to itself. Classic integer
columns cannot hold it. The right treatment depends on *why* the value is
absent. Filling with the mean is the common default. But it shrinks variance
and weakens correlations. An indicator column is often the more honest choice.

Split-apply-combine answers most questions about group totals and averages.
`agg` reduces each group to one row. `transform` spreads the group's value back
to the original shape, which is what group-relative features need. `groupby`
silently drops rows with missing keys unless you tell it not to.

The size of a join's output is $\sum_k m_L(k)m_R(k)$. So an unchecked
many-to-many join multiplies rows and corrupts every later total and average,
without ever failing. Pass `validate=`, use `indicator=True`, and check row
counts on both sides.

Dtypes are not a small detail. A string column with object dtype stores a
boxed Python string on every row, and it is often the biggest memory cost.
`category` replaces that with one small integer per row. It often cuts total
memory several times over.
