---
id: part-02-assessment
status: final
---

## How to use this

This has the same structure as {{part:1}}: a knowledge check, a big
assignment, an open-ended challenge, and interview preparation.

The assignment is the part that matters. Part II's material only becomes real
when you build something that has to keep working. The project below is, on
purpose, the smallest thing that makes you use every chapter at once.

---

## Knowledge Check

Twenty questions. Answer them without looking anything up. Each one names the
chapter where you can check your answer.

1. What does `b = a` do when `a` is a list? What does `b.append(1)` then do to
   `a`, and why? [{{ch:py-fundamentals}}]

2. Why is a mutable default argument a bug? Show the fix.
   [{{ch:py-fundamentals}}]

3. Give a case where `if not x:` and `if x is None:` behave differently, and
   the difference matters. [{{ch:py-fundamentals}}]

4. What is the complexity of `x in lst` compared with `x in set`? What
   difference does that make to an algorithm when the check sits inside a
   loop? [{{ch:py-fundamentals}}]

5. `@d` applied to `f` means the same as which single line? What does
   `functools.wraps` keep intact, and what breaks without it?
   [{{ch:py-functions-classes}}]

6. Why must a `@contextmanager` generator wrap its yield in `try/finally`?
   [{{ch:py-functions-classes}}]

7. Are type hints enforced while the program runs? What are they for?
   [{{ch:py-functions-classes}}]

8. What is the difference between declared constraints and a lock file? Which
   one does a published library commit? [{{ch:py-environments}}]

9. Why is dependency resolution NP-complete? [{{ch:py-environments}}]

10. Name four things, beyond code and dependencies, that you must control for
    a reproducible experiment. [{{ch:py-environments}}]

11. Why is a NumPy array 50-100× faster than a list for numerical work? Give
    two separate reasons. [{{ch:py-numpy}}]

12. Which of these return a view, and which a copy: `a[1:4]`, `a[a > 0]`,
    `a[[0, 2]]`, `a.T`, `a.reshape(2, 5)`? [{{ch:py-numpy}}]

13. What shape do you get when you broadcast `(1000, 1)` with `(1000,)`? Why is
    that dangerous? [{{ch:py-numpy}}]

14. What does `axis=1` mean in `a.sum(axis=1)`? State the general rule.
    [{{ch:py-numpy}}]

15. Why is `a.T` free, while `np.ascontiguousarray(a.T)` is not?
    [{{ch:py-numpy}}]

16. Why does pandas line rows up by their index labels rather than by their
    position? Give one benefit and one danger. [{{ch:py-pandas}}]

17. Why is `df[df.a > 0]["b"] = 1` unreliable? What is the correct form?
    [{{ch:py-pandas}}]

18. What does `validate="one_to_one"` protect against? What goes wrong without
    it? [{{ch:py-pandas}}]

19. Four datasets have the same mean, variance, correlation and regression
    line. What does that tell you about reporting only summary statistics?
    [{{ch:py-visualization}}]

20. Why must a bar chart's axis start at zero, when a line chart's need not?
    [{{ch:py-visualization}}]

**Bonus.** Why does retrying without *jitter* (a small random delay) make an
outage worse? And: for pure-Python work that is limited by the CPU, when are
separate processes *slower* than running everything one after another?
[{{ch:py-io-apis-sql}}, {{ch:py-engineering}}]

---

## Practical Assignment

### Build a reproducible data pipeline, properly packaged

Not a notebook. A package that someone else can install, run, and trust.

**The task**

Take in data from a JSON API and a CSV file. Clean the data and join the two
sources. Build features. Produce a diagnostic report. Save the result. The
whole thing must be reproducible from a lock file and a seed.

```text
pipeline/
├── pyproject.toml            ← deps, tool config, all of it
├── uv.lock  (or requirements.lock)   ← committed
├── README.md
├── src/pipeline/
│   ├── __init__.py
│   ├── config.py             ← dataclasses, not dicts
│   ├── ingest.py             ← API client + CSV reader
│   ├── clean.py              ← pure transformations
│   ├── features.py           ← pure transformations
│   ├── report.py             ← figures
│   └── cli.py                ← the impure shell
├── tests/
│   ├── conftest.py           ← fixtures
│   ├── test_clean.py
│   ├── test_features.py
│   └── test_ingest.py        ← against a local mock server
└── data/                     ← gitignored
```

**Requirements, by chapter**

*Structure and environment* ({{ch:py-environments}}). Use the `src/` layout.
It must install with `pip install -e .`. Configure all tools in
`pyproject.toml`, and commit the lock file. Write `seed_everything` so that it
covers every random-number generator in use. Write a `fingerprint()` that
records the Python version, platform, package versions and git commit, and
save it next to every output.

*Language* ({{ch:py-fundamentals}}, {{ch:py-functions-classes}}). Ingestion
(reading the data in) is a generator pipeline that never holds the full dataset
in memory. Configuration is a `dataclass`. Transformations are pure and never
change their inputs — write a test that proves it. Cross-cutting concerns
(timing, retry) are decorators. Context managers release resources.

*Ingestion* ({{ch:py-io-apis-sql}}). Write a client with retry, exponential
backoff with jitter, and `Retry-After` handling. It should expose cursor
pagination — fetching results page by page using a pointer from the last page —
as a generator. Status codes that should not be retried must fail straight
away. Read the CSV with explicit dtypes. Write the output as Parquet, not CSV,
and add a note in the README explaining why.

*Transformation* ({{ch:py-numpy}}, {{ch:py-pandas}}). No Python loops over rows.
If you write one, justify it in a comment. Every join passes `validate=` and
asserts the row count. Handle missing values with a written-down decision, and
an indicator column where it makes sense. Build at least one group-relative
feature with `transform` (a feature that compares each row to its group).
Shrink the final table's memory use, and measure it before and after.

*Reporting* ({{ch:py-visualization}}). Build a figure with several panels, from
functions that each take an `ax`. Use the Agg backend (which draws without a
screen) and close your figures. Use log scales where the data covers several
orders of magnitude (powers of ten). Do not cut off the bottom of bar axes.

*Engineering* ({{ch:py-engineering}}). Use structured logging throughout, with
the level set by config. Write a test suite. It should cover shapes,
invariants (things that must always hold), edge cases (empty input, a single
row, all-identical values, a category never seen before), determinism, and one
regression test. `ruff` and `mypy` should report nothing. Profile the full run.
Identify the top hotspot, and either speed it up or explain it.

**Acceptance criteria**

- `pip install -e .` then `python -m pipeline.cli --config configs/demo.toml`
  works from a clean environment.
- `pytest` passes when run from outside the project folder.
- `ruff check` and `mypy src/` report nothing.
- Two runs with the same seed produce output that is identical byte for byte.
  Two runs with different seeds do not.
- The test suite catches a bug you add on purpose. Show this by breaking
  something and showing which test fails.
- The README states how much memory you saved, the top hotspot from the
  profile, and one thing you would do differently with 100× the data.

---

## Advanced Challenge

### Make a slow pipeline fast, and prove it

Take the pipeline you built, or any script of your own that processes a fair
amount of data. Speed it up, and measure at every step.

**Part A — Establish the baseline.** Build a benchmark that is representative
(like real use) and repeatable. Report a spread of results, not a single number
({{ch:math-inference}}). Run it enough times to give a confidence interval, and
say how many runs that took.

**Part B — Profile and predict.** Profile with `cProfile` and a line profiler.
Before you speed anything up, use {{eq:amdahl}} to predict the largest possible
speedup from each of the top three hotspots. (Amdahl's law says that speeding
up one part only helps in proportion to how much of the total time that part
takes.) Write your predictions down first.

**Part C — Optimise in order of predicted value.** Work down your list. After
each change, measure again. Compare the speedup you got with the one you
predicted. Where they disagree, explain why. That disagreement is where the
interesting learning is.

**Part D — Use up the single-threaded options before going parallel.** Try
these, in order: a better algorithm, vectorisation, better dtypes, and avoiding
temporary arrays. Only then consider *concurrency* (doing several things at
once). Use {{eq:processes}} to predict whether it will help before you write
it.

**Part E — Find the point where it breaks.** Make the input bigger until
something fails: memory, time, or accuracy. Describe the limit, and say what
change to the design would move it. This is the question {{part:23}} answers on
a larger scale.

**Deliverable.** A report with the baseline spread, the profile, the
predictions, the results you got, and an honest account of where your
predictions were wrong.

---

## Interview Preparation

### Junior

1. What is the difference between a list and a tuple?
2. What does a virtual environment do?
3. What is a decorator?
4. Why use NumPy instead of Python lists for numerical work?
5. What is the difference between `.loc` and `.iloc`?
6. How do you handle missing values in pandas?
7. What is a unit test, and why write one?

### Mid-level

8. Explain the mutable-default-argument trap, and why it happens.
9. When does NumPy return a view rather than a copy, and why does it matter?
10. Explain broadcasting. Give an example where it works but gives the wrong
    answer.
11. What is `SettingWithCopyWarning` telling you?
12. What is the difference between `agg` and `transform` in a groupby?
13. Why is retrying without jitter dangerous?
14. How do you prevent SQL injection (an attack where input is run as database
    code), and why is the fix also faster?
15. What is the GIL (Python's global interpreter lock), and when does it
    matter?

### Senior

16. How would you make a machine-learning experiment reproducible? List
    everything that must be controlled.
17. A colleague's pipeline is slow. Walk through your approach.
18. When do you choose threads, processes, and async? Give the cost model.
19. What do you test in ML code, given that its outputs involve randomness?
20. Explain the N+1 query problem (one query for a list, then one more query
    for each item). How would you detect it in a codebase you do not know?
21. A join quietly doubled your row count. How would you have caught it, and
    what does it do to the metrics computed later?
22. Why is dependency resolution hard, and what does a lock file actually
    guarantee?

### Systems and judgement

23. Your team's notebooks cannot be reproduced, and the models cannot be
    rebuilt. Describe what you would change, in what order, and what you would
    deliver first.
24. You must process a dataset ten times larger than memory, on one machine.
    Describe your approach and its limits.
25. When is pandas the wrong tool, and what would you use instead?

---

## Before moving on

You are ready for {{part:3}} when you can do all of this without looking
anything up:

- Predict whether an operation changes an object or moves a name, and whether
  it returns a view or a copy.
- Set up a project that someone else can reproduce exactly.
- Replace a loop over a million elements with an array expression, and explain
  why it is faster.
- Join two tables without breaking the row count, and prove it.
- Make a diagnostic figure that answers a question a single number cannot.
- Write a test that will catch a regression a year from now, and a log line
  that will be useful at three in the morning.
- Choose between threads, processes, async and vectorisation, based on the
  shape of the work.

{{part:3}} assumes all of this. From here on, code listings will not explain
what a DataFrame is, or why the loop was vectorised.
