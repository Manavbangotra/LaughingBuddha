---
id: py-engineering
number: 20
part: II
tier: focused
status: reviewed
requires: [py-environments, py-functions-classes, py-numpy]
provides: [structured-logging, observability-term, unit-test, test-fixture,
           property-based-testing, regression-test, profiling, memoisation,
           global-interpreter-lock, concurrency, parallelism, coroutine,
           event-loop, static-analysis]
citations: [pep8, pep484, pep703]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Debug step by step with `pdb` and clear reasoning, instead of scattering
   print statements around.
2. Set up logging properly. Explain why logging is not the same as printing.
3. Write tests that will still be useful in a year, including fixtures and
   property-based tests.
4. Explain what to test in a machine-learning codebase, where outputs are
   *stochastic* (they involve randomness and change from run to run).
5. Profile your code before you optimise it, and read what the profiler tells
   you.
6. Tell concurrency apart from parallelism. Choose correctly between threads,
   processes and async.
7. Explain what the GIL limits, and what is changing about it.
8. Use static analysis to catch errors before you run anything.

## 2. Why This Matters

Everything so far has been about making code work. This chapter is about making
it *keep* working. That is a different problem. Over the life of a project, it
is also a bigger one.

Machine-learning code is unusually hard on the standard good practices. There
are three reasons worth naming.

**Failures are silent.** When a web application breaks, it returns a 500 error.
When a training pipeline breaks, it returns a model with slightly worse
accuracy. That looks exactly like a badly chosen hyperparameter (a setting you
pick before training). Because nothing fails loudly, careful habits matter
*more* here, not less.

**Feedback is slow.** Say a bug shows up forty minutes into a training run.
Then every time you poke at it, you lose another forty minutes. When the
alternative is that slow, static analysis and a fast test suite are worth a
great deal.

**Outputs are stochastic.** You cannot write a test that says "the model gets
94.2% accuracy", because the number shifts between runs.
{{sec:5-formal-explanation}} covers what you test instead. The answer is not
obvious.

The practices in this chapter are logging, testing, profiling, and choosing the
right concurrency model. They are the difference between a project that speeds
up as it grows and one that grinds to a halt.

## 3. Prerequisites

You need {{ch:py-environments}} for project structure and `pyproject.toml`,
which is where all these tools are configured. You need
{{ch:py-functions-classes}} for decorators, because a pytest fixture is a
decorator. You need {{ch:py-numpy}} for vectorisation, which is what profiling
will usually tell you to use.

## 4. Intuitive Explanation

### 4.1 Debugging is narrowing, not staring

When you hit a bug, the instinct is to read the code until the error jumps out.
That works for simple bugs. It fails for the interesting ones.

The reliable method is **bisection on the state space**. You know the input is
correct and the output is wrong. So the fault lies somewhere between them. Check
the state in the middle. That halves the search area. Keep repeating, and you
find the fault in $\log_2 n$ steps instead of waiting for inspiration.

In plain words: it is the guessing game "higher or lower". Each check rules out
half of the places the bug could be hiding. With a thousand lines, about ten
checks are enough.

`print` is a fair tool for this, and often the fastest one. But `breakpoint()`
is better in many cases. It drops you into an interactive debugger at that
line. There you can inspect any variable, try out expressions, and step forward
— with no editing, re-running and waiting.

> PRODUCTION TIP: `breakpoint()` has been built into Python since Python 3.7. It
> obeys the `PYTHONBREAKPOINT` environment variable. Setting that to `0` turns
> off every breakpoint in the codebase without editing a single file. That is
> what makes it safe to leave one inside an error branch that rarely runs.

### 4.2 Logging is not printing

`print` writes a string to stdout (standard output, usually the terminal).
Logging adds three things: a **severity** (how serious the message is), a
**source** (which part of the code sent it), and a **timestamp**. It also lets
you decide, while the program is running, which messages to keep.

```python {tier=C name=logging-basic}
logger.debug("cache lookup for %s", key)      # verbose; off in production
logger.info("epoch %d complete, loss=%.4f", epoch, loss)
logger.warning("retrying after %s", exc)      # unexpected but handled
logger.error("failed to load checkpoint")     # something broke
logger.exception("unhandled")                 # error + full traceback
```

What you gain is control. During development you turn on `DEBUG` and see
everything. In production you turn on `INFO`, and the debug calls cost almost
nothing. You cannot do that with `print` unless you edit the code.

{{term:structured-logging}} goes a step further. It writes each record as named
fields instead of a sentence. For example,
`logger.info("trained", extra={"epoch": 3, "loss": 0.21})` produces a record
that a log system can filter and add up. You could ask "show me every run where
loss went above 0.5". You cannot do that with free-form text.

### 4.3 Testing stochastic code

The obvious objection to testing ML code is that its outputs are not
deterministic — they are not the same every time. The answer is to test
**properties and contracts**, not exact values. A *contract* is a promise the
code makes, such as "the output always has this shape".

{#tbl:what-to-test caption="What to test in a machine-learning codebase. The left column is testable; asserting a specific accuracy is not."}

| Test | Example |
|---|---|
| Shapes | model output is `(batch, n_classes)` |
| Invariants | probabilities sum to 1; loss is non-negative |
| Boundaries | empty input, single row, all-identical values |
| Determinism | same seed gives the same result |
| Equivalence | vectorised version matches the loop version |
| Gradients | analytic gradient matches finite differences |
| Regression | a fixed input still produces the recorded output |
| Direction | loss decreases over a few training steps |

A few of these need a word. An *invariant* is something that must always be
true. *Finite differences* means estimating a gradient by nudging the input a
tiny amount and seeing how the output changes. A *regression* test checks that
something which used to work still works.

The last row is the closest you get to testing "does it learn". It is a good
*smoke test* — a quick check that nothing is badly broken. Train for twenty
steps on ten examples, and check that the loss went down. In a few seconds it
catches a large share of wiring mistakes.

### 4.4 Measure before optimising

People's guesses about where the time goes are wrong so often that guessing is
not a plan. {{term:profiling}} measures it instead.

The usual result: 90% of the time is spent in one place you never suspected.
The code you were about to speed up accounts for just 2%. Speeding up that 2%
can, at best, make the program 2% faster. This is an example of *Amdahl's law*,
which {{sec:6-mathematical-foundation}} puts numbers on.

In plain words: if your commute is mostly waiting for the bus, buying faster
running shoes will not get you to work much sooner.

## 5. Formal Explanation

### 5.1 Logging configuration

```python {tier=C name=logging-config}
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)
```

Three rules matter.

**Use `logging.getLogger(__name__)`**, not the root logger. Loggers form a tree
that follows your module names. So you can turn up the detail for one
subpackage without drowning in messages from everything else.

**Use lazy formatting.** Write `logger.debug("value %s", x)`, not
`logger.debug(f"value {x}")`. With the f-string, Python builds the message
whether or not it is ever shown. Inside a loop that runs millions of times, with
`DEBUG` switched off, that is real cost for output that nobody sees.

**Libraries should not configure logging.** A library adds a `NullHandler` (a
handler that does nothing) and lets the application decide. A library that
calls `basicConfig` takes over the application's settings.

### 5.2 Tests with pytest

```python {tier=C name=pytest-basics}
import pytest

def test_standardise_gives_unit_variance():
    out = standardise([1.0, 2.0, 3.0, 4.0])
    assert np.isclose(out.std(), 1.0)

@pytest.fixture
def sample_frame():
    """Shared setup. Teardown goes after the yield."""
    return pd.DataFrame({"a": [1, 2, 3]})

@pytest.mark.parametrize("n,expected", [(0, 1), (1, 1), (5, 120)])
def test_factorial(n, expected):
    assert factorial(n) == expected

def test_raises_on_negative():
    with pytest.raises(ValueError, match="must be non-negative"):
        factorial(-1)
```

A {{term:test-fixture}} is a decorated function that does setup work, such as
creating test data. Pytest passes it into your test when a parameter has the
same name. `parametrize` runs the same test over many inputs and reports on
each one separately.

### 5.3 Property-based testing

Example-based tests check only the cases you thought of.
{{term:property-based-testing}} works differently. You state a property that
should be true for *all* inputs. The framework then searches for an input that
breaks it — a counterexample.

```python {tier=C name=hypothesis-style}
# with the `hypothesis` library
@given(st.lists(st.floats(allow_nan=False, allow_infinity=False), min_size=2))
def test_standardise_always_centres(values):
    assume(len(set(values)) > 1)
    assert abs(standardise(values).mean()) < 1e-9
```

The framework generates hundreds of inputs. These include the nasty ones you
would never think to write: empty lists, single elements, all-identical values,
huge values, negative zero. When it finds a failure, it *shrinks* it down to the
smallest input that still fails, so the bug is easy to see.

{{sec:7-implementation}} builds a small version from scratch, because the
mechanism is worth seeing.

### 5.4 Profiling

There are three tools, each answering a different question:

```bash {tier=C name=profiling-tools}
python -m cProfile -s cumtime train.py     # which functions, cumulatively
python -m timeit -s "setup" "statement"    # microbenchmark one line
python -m tracemalloc                      # where memory is allocated
```

`cProfile` gives call counts and time for each function. The column that
usually matters is `cumtime`, the total time including every function it calls.
That column finds the expensive *branch* of your program, rather than just the
single expensive function at the end of it.

A line profiler (`line_profiler`) zooms in to individual lines inside a
function. That is usually your next question.

> IMPORTANT: Profile a *representative* workload — one that looks like the real
> thing. If you profile on 100 rows when production has 10 million, you are
> mostly measuring start-up cost, not the thing you care about. Profilers also
> slow the code down themselves; `cProfile` can make it several times slower.
> So use it to find *relative* hotspots, not exact timings.

### 5.5 Concurrency and the GIL

There are three models. Choosing the right one matters more than tuning inside
the wrong one.

{#tbl:concurrency-models caption="Choosing a concurrency model. The question is always whether the work is waiting or computing."}

| Model | Good for | Parallel? | Cost |
|---|---|---|---|
| `threading` | I/O-bound: files, network, database | no (GIL) | shared memory, races |
| `multiprocessing` | CPU-bound pure Python | yes | process overhead, pickling |
| `asyncio` | many concurrent I/O operations | no | requires async all the way down |
| NumPy / native libs | CPU-bound numeric work | **yes** | already done for you |

*I/O-bound* work spends most of its time waiting for input or output — a file,
a network reply, a database. *CPU-bound* work spends most of its time
calculating. A *race* is a bug where two threads change the same data and the
result depends on who gets there first.

The {{term:global-interpreter-lock}} (the GIL) lets only one thread run Python
bytecode at a time. So threads do not speed up pure-Python calculations. They
do help with I/O, because a thread that is waiting on the network lets go of
the GIL while it waits.

The fourth row is the one people forget. NumPy lets go of the GIL while its
compiled code runs. So a matrix multiply really does run in parallel across
your CPU cores. For number-crunching, the answer is usually not "add threads"
but "use arrays" ({{ch:py-numpy}}).

> RESEARCH NOTE: PEP 703 {{cite:pep703}} makes the GIL optional. Its status is
> **Final** — it has been accepted. A first implementation shipped in Python
> 3.13 as a separate `--disable-gil` build. It has a reported 5-6% slowdown for
> single-threaded code. Default builds are unchanged, so the advice above still
> holds for almost every reader today. {{maturity:EXPERIMENTAL}} The point to
> remember is that the GIL belongs to one implementation of Python at one
> moment in time. It is not a permanent fact about the language.

{{term:concurrency}} means structuring a program so that several things are in
progress at once. {{term:parallelism}} means actually running them at the same
instant. Async gives you concurrency without parallelism, and that is exactly
right for I/O.

In plain words: a cook who puts the pasta on, then chops vegetables while it
boils, is working concurrently. Two cooks chopping at the same time are working
in parallel.

### 5.6 Static analysis

{{term:static-analysis}} finds errors by reading your code, without running it:

- **`ruff`** handles linting (spotting suspicious code) and formatting. It is
  extremely fast and replaces several older tools. It catches unused imports,
  mutable default arguments ({{ch:py-fundamentals}}), and variables that hide a
  built-in name.
- **`mypy` or `pyright`** check types against the annotations described in
  {{cite:pep484}}.

Both are configured in `pyproject.toml` and run in CI (the automatic checks on
every code change). If your feedback loop is forty minutes long, catching a
type error in one second pays for itself many times over.

## 6. Mathematical Foundation

### 6.1 Amdahl's law

Suppose you make a fraction $p$ of a program's running time faster by a factor
$s$. The overall speedup is

$$
S = \frac{1}{(1 - p) + \dfrac{p}{s}}
$$ (eq:amdahl)

and the limit as $s \to \infty$ is

$$
S_{\max} = \frac{1}{1 - p}
$$ (eq:amdahl-limit)

In plain words: the part you did not touch still takes as long as before. Even
if you make your part take zero time, the program can never be faster than the
untouched part allows.

The consequences are harsh, and they are why profiling comes first.

{#tbl:amdahl caption="Maximum achievable speedup by fraction optimised. Making a 20% component infinitely fast yields 1.25×."}

| Fraction optimised | Speedup at $s = 10$ | Limit as $s \to \infty$ |
|---|---|---|
| 10% | 1.10× | 1.11× |
| 50% | 1.82× | 2× |
| 90% | 5.26× | 10× |
| 99% | 9.17× | 100× |

Take a part that is responsible for 10% of the running time. Speeding it up
cannot make the program more than 11% faster, however good your optimisation
is. Finding the part that takes 90% is worth far more than any cleverness spent
on the wrong one. That is the whole argument for measuring first.

The same equation applies to running work in parallel. Then $p$ is the fraction
that can be split across cores. A workload that is 95% parallel can never get
more than 20× faster, however many cores you add. This idea returns in
{{ch:inf-parallelism}}.

### 6.2 What a test suite is actually worth

A test's value is not mainly the bug it catches today. It is insurance against
future changes.

Let $c_w$ be the cost of writing a test and $c_r$ its cost each time it runs.
Let $n$ be the number of runs over the project's life. Let $p$ be the chance it
eventually catches a regression, and $c_b$ the cost of that regression reaching
production. The test is worth writing when

$$
p \cdot c_b > c_w + n \cdot c_r
$$ (eq:test-value)

In plain words: the expected cost of the bug it prevents must be bigger than
the cost of writing and running it.

Two things follow. First, $c_r$ is a few seconds, while $c_b$ for a silently
wrong model in production is large. So even a small $p$ justifies the test.
Second, $c_w$ is paid once, while $c_b$ grows with how long the code lives. So
**tests are worth more on code that will change often**, and fairly little on a
one-off script.

This is why a throwaway notebook and a training pipeline deserve different
answers. "Always test everything" is as wrong as "never test".

### 6.3 The cost model for concurrency choices

Take $n$ tasks. Each spends $t_{io}$ waiting and $t_{cpu}$ computing:

$$
T_{\text{sequential}} = n(t_{io} + t_{cpu})
$$ (eq:sequential)

$$
T_{\text{threads}} \approx \max(t_{io}) + n\,t_{cpu}
\qquad\text{(GIL serialises the CPU part)}
$$ (eq:threads)

$$
T_{\text{processes}} \approx \frac{n(t_{io} + t_{cpu})}{k} + n\,c_{\text{ipc}}
$$ (eq:processes)

Here $k$ is the number of worker processes. $c_{\text{ipc}}$ is the cost per
task of pickling the arguments and results to send them between processes
(IPC stands for inter-process communication).

Reading these off gives you the decision rule.

- When $t_{io} \gg t_{cpu}$ (mostly waiting), threads win. The waiting overlaps,
  and the CPU part that runs one-at-a-time is tiny.
- When $t_{cpu} \gg t_{io}$ (mostly computing), processes win, *as long as*
  $c_{\text{ipc}}$ is small compared with $t_{cpu}$.
- When each task does only a little work, $n\,c_{\text{ipc}}$ takes over, and
  multiprocessing is **slower than doing the tasks one after another**. That
  surprises people. {{sec:7-implementation}} demonstrates it.

In plain words: hiring helpers only pays if the job is bigger than the effort
of explaining it to them.

## 7. Implementation

```python {tier=A name=testing-and-profiling}
"""Logging, testing, profiling, and Amdahl's law — measured.
"""
import cProfile
import io
import logging
import pstats
import random
import time

import numpy as np

# --- logging: levels, lazy formatting, and the hierarchy --------------------
print("=" * 66)
print("logging")
print("=" * 66)

logging.basicConfig(level=logging.INFO,
                    format="%(levelname)-8s %(name)s | %(message)s",
                    force=True)
logger = logging.getLogger("demo.pipeline")

logger.debug("this is suppressed at INFO level")
logger.info("epoch %d complete, loss=%.4f", 3, 0.2143)
logger.warning("retrying after %s", "connection reset")

# Lazy formatting is not a style preference; it is a cost.
class Expensive:
    def __str__(self):
        time.sleep(0.001)          # pretend this is costly to render
        return "expensive-value"


t0 = time.perf_counter()
for _ in range(200):
    logger.debug("value is %s", Expensive())     # __str__ never called
lazy = time.perf_counter() - t0

t0 = time.perf_counter()
for _ in range(200):
    logger.debug(f"value is {Expensive()}")      # __str__ ALWAYS called
eager = time.perf_counter() - t0

print(f"\n200 suppressed DEBUG calls:")
print(f"  lazy  'msg %s', arg : {lazy*1000:>7.1f} ms")
print(f"  eager f'msg {{arg}}'  : {eager*1000:>7.1f} ms   <- {eager/lazy:.0f}x")
print("The f-string formats the message even though nothing is emitted.")

# --- a minimal property-based tester ----------------------------------------
print("\n" + "=" * 66)
print("property-based testing, from scratch")
print("=" * 66)


def standardise(values):
    arr = np.asarray(values, dtype=float)
    std = arr.std()
    return (arr - arr.mean()) / (std if std else 1.0)


def check_property(prop, generator, trials=400, seed=0):
    """Search for a counterexample, then shrink it to something minimal."""
    rng = random.Random(seed)
    for _ in range(trials):
        case = generator(rng)
        try:
            if prop(case):
                continue
        except Exception:
            pass
        # Found a failure. Shrink by repeatedly trying smaller inputs.
        shrunk = case
        improved = True
        while improved:
            improved = False
            for candidate in ([shrunk[:len(shrunk)//2], shrunk[1:],
                               shrunk[:-1]] if len(shrunk) > 1 else []):
                try:
                    ok = prop(candidate)
                except Exception:
                    ok = False
                if not ok and len(candidate) < len(shrunk):
                    shrunk, improved = candidate, True
                    break
        return shrunk
    return None


def gen_floats(rng):
    n = rng.randint(1, 8)
    return [rng.choice([rng.uniform(-100, 100), 0.0, 1e9, -1e9])
            for _ in range(n)]


# Property 1: standardising always centres the data. TRUE, and it passes.
cx = check_property(lambda v: abs(standardise(v).mean()) < 1e-6,
                    gen_floats)
print(f"property 'mean is zero'      : "
      f"{'PASSED' if cx is None else f'failed on {cx}'}")

# Property 2: the result always has unit variance. FALSE — constant input.
cx = check_property(lambda v: abs(standardise(v).std() - 1.0) < 1e-6,
                    gen_floats)
print(f"property 'std is one'        : "
      f"{'PASSED' if cx is None else f'FAILED, shrunk to {cx}'}")
print("  The framework found the constant-input case, which the guard in")
print("  standardise() handles by returning zeros — a real edge case that an")
print("  example-based test would only cover if you had thought of it.")

# --- gradient checking as a test (Chapter 11) --------------------------------
print("\n" + "=" * 66)
print("testing what is testable in ML code")
print("=" * 66)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def loss_and_grad(w, X, y):
    p = np.clip(sigmoid(X @ w), 1e-12, 1 - 1e-12)
    loss = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    grad = X.T @ (p - y) / len(y)
    return loss, grad


rng = np.random.default_rng(0)
X = rng.normal(size=(40, 5))
y = (rng.random(40) < 0.5).astype(float)
w = rng.normal(size=5)

# Test 1: shapes and invariants.
loss, grad = loss_and_grad(w, X, y)
assert grad.shape == w.shape, "gradient must match parameter shape"
assert loss >= 0, "cross-entropy is non-negative"
print(f"shape and invariant tests    : PASSED (loss={loss:.4f})")

# Test 2: the analytic gradient matches finite differences.
h = 1e-6
numeric = np.array([
    (loss_and_grad(w + h * np.eye(5)[i], X, y)[0]
     - loss_and_grad(w - h * np.eye(5)[i], X, y)[0]) / (2 * h)
    for i in range(5)])
err = np.abs(grad - numeric).max()
assert err < 1e-6, f"gradient check failed: {err}"
print(f"gradient check               : PASSED (max error {err:.2e})")

# Test 3: determinism under a fixed seed.
def run(seed):
    r = np.random.default_rng(seed)
    return float(r.normal(size=100).mean())


assert run(42) == run(42)
print(f"determinism under fixed seed : PASSED")

# Test 4: loss decreases — the cheapest useful smoke test.
w_train = np.zeros(5)
losses = []
for _ in range(30):
    l, g = loss_and_grad(w_train, X, y)
    losses.append(l)
    w_train -= 0.5 * g
assert losses[-1] < losses[0], "loss must decrease"
print(f"loss decreases over 30 steps : PASSED "
      f"({losses[0]:.4f} -> {losses[-1]:.4f})")

# --- profiling, and eq. 20.1 -------------------------------------------------
print("\n" + "=" * 66)
print("profile before optimising")
print("=" * 66)


def slow_component(n):
    return sum(i * i for i in range(n))          # the dominant cost


def fast_component(n):
    return sum(range(n))                          # the minor cost


def workload():
    total = 0
    for _ in range(30):
        total += slow_component(20_000)
        total += fast_component(20_000)
    return total


buf = io.StringIO()
profiler = cProfile.Profile()
profiler.enable()
workload()
profiler.disable()
pstats.Stats(profiler, stream=buf).sort_stats("cumtime").print_stats(6)
lines = [l for l in buf.getvalue().splitlines()
         if "component" in l or "cumtime" in l]
print("\n".join(lines[:4]))

# Measure the true split, then apply Amdahl.
t0 = time.perf_counter()
for _ in range(30):
    slow_component(20_000)
t_slow = time.perf_counter() - t0
t0 = time.perf_counter()
for _ in range(30):
    fast_component(20_000)
t_fast = time.perf_counter() - t0
p_slow = t_slow / (t_slow + t_fast)

print(f"\nmeasured split: slow_component is {p_slow:.1%} of runtime")
print(f"\n{'optimise':<18} {'by 10x':>9} {'by inf':>9}   (eq. 20.1)")
for label, p in (("the slow part", p_slow), ("the fast part", 1 - p_slow)):
    s10 = 1 / ((1 - p) + p / 10)
    smax = 1 / (1 - p)
    print(f"{label:<18} {s10:>8.2f}x {smax:>8.2f}x")
print("\nMaking the fast component infinitely fast barely helps. This is why")
print("guessing where the time goes is not a strategy.")
```

## 8. Practical Example

Choosing a concurrency model is a decision with a cost model behind it. The
surprising cases are worth measuring, not assuming.

```python {tier=A name=concurrency-choice}
"""Threads, processes, async and NumPy — measured against eqs. 20.4-20.6.

Includes the case people get wrong: multiprocessing being slower than
sequential when per-task work is small.
"""
import asyncio
import math
import multiprocessing as mp
import sys
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

import numpy as np

N_TASKS = 8
IO_SECONDS = 0.12


# --- an I/O-bound task: mostly waiting ---------------------------------------
def io_task(_):
    time.sleep(IO_SECONDS)          # sleep releases the GIL
    return 1


# --- a CPU-bound task: pure Python arithmetic --------------------------------
def cpu_task(n):
    total = 0.0
    for i in range(1, n):
        total += math.sqrt(i) * math.sin(i)
    return total


def timeit(fn):
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


print("=" * 70)
print(f"I/O-bound: {N_TASKS} tasks x {IO_SECONDS}s of waiting")
print("=" * 70)

seq = timeit(lambda: [io_task(i) for i in range(N_TASKS)])
thr = timeit(lambda: list(ThreadPoolExecutor(N_TASKS).map(io_task,
                                                          range(N_TASKS))))


async def async_task():
    await asyncio.sleep(IO_SECONDS)
    return 1


async def async_all():
    return await asyncio.gather(*(async_task() for _ in range(N_TASKS)))


asy = timeit(lambda: asyncio.run(async_all()))

print(f"{'sequential':<16} {seq:>7.3f}s   (eq. 20.4: n*t_io = "
      f"{N_TASKS*IO_SECONDS:.2f}s)")
print(f"{'threads':<16} {thr:>7.3f}s   {seq/thr:>5.1f}x faster")
print(f"{'asyncio':<16} {asy:>7.3f}s   {seq/asy:>5.1f}x faster")
print("\nBoth overlap the waiting. The GIL is irrelevant here because a")
print("sleeping thread is not executing bytecode (eq. 20.5).")

print("\n" + "=" * 70)
print("CPU-bound pure Python")
print("=" * 70)

WORK = 400_000
seq_cpu = timeit(lambda: [cpu_task(WORK) for _ in range(N_TASKS)])
thr_cpu = timeit(lambda: list(ThreadPoolExecutor(N_TASKS).map(
    cpu_task, [WORK] * N_TASKS)))

n_cores = mp.cpu_count()
if sys.platform != "win32":
    proc_cpu = timeit(lambda: list(ProcessPoolExecutor(
        min(n_cores, N_TASKS)).map(cpu_task, [WORK] * N_TASKS)))
else:
    proc_cpu = float("nan")

print(f"{'sequential':<16} {seq_cpu:>7.3f}s")
print(f"{'threads':<16} {thr_cpu:>7.3f}s   {seq_cpu/thr_cpu:>5.2f}x "
      f"<- no speedup: the GIL serialises bytecode")
print(f"{'processes':<16} {proc_cpu:>7.3f}s   {seq_cpu/proc_cpu:>5.2f}x "
      f"<- real parallelism across {n_cores} cores")

print("\n" + "=" * 70)
print("the case people get wrong: small tasks in processes")
print("=" * 70)

TINY = 300
tiny_seq = timeit(lambda: [cpu_task(TINY) for _ in range(2000)])
if sys.platform != "win32":
    tiny_proc = timeit(lambda: list(ProcessPoolExecutor(n_cores).map(
        cpu_task, [TINY] * 2000, chunksize=1)))
else:
    tiny_proc = float("nan")

print(f"2000 tiny tasks, sequential : {tiny_seq:>7.3f}s")
print(f"2000 tiny tasks, processes  : {tiny_proc:>7.3f}s   "
      f"{'SLOWER' if tiny_proc > tiny_seq else 'faster'} "
      f"({tiny_proc/tiny_seq:.1f}x)")
print("\nEach task must be pickled, sent to a worker, and the result sent")
print("back. When per-task work is smaller than that overhead, eq. 20.6's")
print("n*c_ipc term dominates and parallelism costs more than it saves.")
print("Raising chunksize amortises it — but the real fix is bigger tasks.")

print("\n" + "=" * 70)
print("the option people forget: don't use Python for the loop")
print("=" * 70)


def cpu_task_numpy(n):
    i = np.arange(1, n, dtype=np.float64)
    return float((np.sqrt(i) * np.sin(i)).sum())


t_np = timeit(lambda: [cpu_task_numpy(WORK) for _ in range(N_TASKS)])
same = math.isclose(cpu_task(WORK), cpu_task_numpy(WORK), rel_tol=1e-9)
print(f"{'numpy, 1 thread':<18} {t_np:>7.3f}s   {seq_cpu/t_np:>5.1f}x vs "
      f"sequential Python")
print(f"{'(processes were)':<18} {proc_cpu:>7.3f}s   {seq_cpu/proc_cpu:>5.1f}x")
print(f"identical result: {same}")
print("\nVectorising beat multiprocessing on one core, with no IPC, no")
print("pickling and no pool to manage. For numerical work the first question")
print("is not 'how do I parallelise this loop' but 'why is there a loop'.")

print("\n" + "=" * 70)
print("decision rule")
print("=" * 70)
print("  waiting on I/O            -> threads or asyncio")
print("  numeric computation       -> NumPy (already parallel, GIL released)")
print("  CPU-bound pure Python,")
print("    large tasks             -> processes")
print("    small tasks             -> batch them first, or stay sequential")
```

## 9. Common Mistakes

**Debugging by adding prints and re-running.** Use `breakpoint()`.

**Using `print` instead of logging.** You get no levels, no source, and no
control while the program runs.

**Using f-strings in log calls.** The message gets built even when it is never
shown.

**Configuring logging inside a library.** It takes over the application's
settings.

**Testing for exact metric values.** Test properties, shapes, invariants and
direction instead.

**Testing only the happy path.** Empty input, a single row and constant input
are where the bugs hide.

**Optimising before profiling.** By Amdahl's law, picking the wrong 10% caps
you at 1.11×.

**Profiling a workload that is not representative.** You end up measuring
start-up, not the busy part of the code.

**Using threads for CPU-bound Python.** The GIL makes them take turns. You get
overhead and no speedup.

**Using processes for small tasks.** The IPC overhead is bigger than the work.

**Reaching for concurrency before vectorisation.** For number-crunching, NumPy
is usually both simpler and faster.

**Skipping static analysis.** One second in CI, versus finding the bug forty
minutes into a training run.

**Bare `except`.** See {{ch:py-fundamentals}}. It hides exactly the failures
that logging exists to bring to light.

## 10. Connection to Previous Chapters

{{ch:py-environments}} gave you `pyproject.toml`, where pytest, ruff and mypy
are all configured. It also gave you the habits of reproducibility that testing
depends on. {{ch:py-functions-classes}} gave you decorators — a pytest fixture
is one. It also gave you pure functions (functions with no side effects), which
can be tested in a single line. {{ch:py-numpy}} gave you vectorisation. The
concurrency comparison in {{sec:8-practical-example}} shows it is usually the
better answer. {{ch:math-derivatives}} gave you the gradient check that is used
here as a test.

Beyond Part II: {{ch:mle-reproducibility}} extends testing to whole
experiments. {{ch:ops-observability}} extends logging to distributed tracing
(following one request across many machines). {{ch:ev-framework}} builds a full
evaluation harness on these foundations. {{ch:inf-parallelism}} applies
Amdahl's law to splitting a model across devices. {{ch:sd-async}} builds on the
async model for serving.

Style follows {{cite:pep8}}. Type annotations follow {{cite:pep484}}. The GIL
discussion follows {{cite:pep703}}.

## 11. Exercises

**Beginner**

1. Add logging at four levels to a function. Show how to filter by level.
2. Write three pytest tests for a function. Make one of them use
   `pytest.raises`.
3. Use `breakpoint()` to inspect a variable halfway through a function.
4. Profile a script with `cProfile`. Find the largest `cumtime` entry.
5. Explain the difference between concurrency and parallelism, in one sentence
   each.

**Intermediate**

6. Write a fixture that creates a temporary directory, and a test that uses it.
   Confirm that the directory is cleaned up afterwards.
7. Parametrize a test over eight input cases, including two edge cases.
8. Measure the cost of eager versus lazy log formatting inside a busy loop.
9. Use {{eq:amdahl}} to compute the speedup from making a 40% component 5×
   faster. Also compute the limit.
10. Time threads against processes for an I/O task and for a CPU task. Explain
    both results.
11. Write a gradient check as a pytest test for a function of your own.

**Advanced**

12. Build a property-based tester that shrinks failures. Use it to find a bug in
    a function you wrote.
13. Find the task size at which multiprocessing becomes faster than running
    tasks one after another on your machine. Explain it with {{eq:processes}}.
14. Profile a script that uses NumPy heavily. Explain why `cProfile` assigns so
    little time to the array operations.
15. Write a pytest plugin or fixture that fails any test that takes longer than
    a set time limit.
16. Explain what removing the GIL {{cite:pep703}} would change, and would not
    change, about the results in {{sec:8-practical-example}}.

**Implementation**

17. Add a full test suite to the pipeline from {{ch:py-functions-classes}}:
    shapes, invariants, edge cases, determinism, and a regression test.
18. Configure `ruff` and `mypy` in `pyproject.toml`. Run them over your code and
    fix everything they report.
19. Build a `@timed` decorator that writes structured log records. Combine a
    run's output into a summary for each function.
20. Take a slow script and profile it. Optimise the top item, then profile
    again. Write down the real speedup and compare it with Amdahl's prediction.

**Reasoning**

21. Use {{eq:test-value}} to argue for a testing policy that treats exploratory
    notebooks differently from production pipelines.
22. ML failures are silent. Which practice in this chapter does the most to deal
    with that, and why?

## 12. Chapter Summary

Debugging means halving the search space, not staring at code. `breakpoint()`
beats adding prints and re-running. You can switch it off everywhere through an
environment variable.

Logging differs from printing. It carries a severity, a source and a timestamp,
and it lets you choose at run time what to keep. Use `getLogger(__name__)`.
Use lazy `%s` formatting so messages you hide cost nothing. Never configure
logging inside a library.

You can test machine-learning code even though its outputs are random, because
you test properties rather than exact values. Those properties are: shapes,
invariants, boundaries, determinism with a fixed seed, agreement between two
implementations, gradient checks, regression fixtures, and the direction of the
loss. Property-based testing generates the nasty inputs you would not have
written, and shrinks each failure to the smallest case.

Profile before you optimise. By Amdahl's law, improving a fraction $p$ of the
running time can give a speedup of at most $1/(1-p)$. So optimising a 10%
component can never beat 1.11×, however good the optimisation. Finding the
right component is worth more than any cleverness spent on the wrong one.

Concurrency is about structure; parallelism is about running at the same
instant. Threads help with I/O, because a thread that is waiting releases the
GIL. They do not help with pure-Python calculation, because the GIL makes the
bytecode take turns. Processes give real parallelism, but you pay for pickling.
That makes them *slower than sequential* when each task is small. For
number-crunching, the right answer is usually neither: NumPy releases the GIL,
and vectorisation on one core beats multiprocessing.

The GIL belongs to one implementation at one moment in time. PEP 703 is
accepted and shipping as an experiment, so the limit is being removed. It is
happening slowly enough that the advice above still holds for the Python build
almost every reader has.

Static analysis catches, in seconds, errors that would otherwise appear forty
minutes into a training run. That is the best return on effort in this
chapter.
