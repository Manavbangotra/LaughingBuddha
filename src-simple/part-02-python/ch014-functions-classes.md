---
id: py-functions-classes
number: 14
part: II
tier: focused
status: reviewed
requires: [py-fundamentals]
provides: [pure-function, side-effect, decorator, context-manager, dataclass,
           type-hint, protocol-term, duck-typing, namespace, module-term]
citations: [pep8, pep484]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell pure functions apart from functions with side effects. Explain why that
   difference decides how easy a function is to test.
2. Use Python's argument forms correctly: positional, keyword, defaults,
   `*args`, `**kwargs`, and keyword-only parameters.
3. Write and read type hints. Explain what they do and do not enforce.
4. Choose sensibly between a function, a `dataclass`, and a full class.
5. Write decorators, including ones that take arguments. Explain what
   `functools.wraps` keeps intact.
6. Write context managers, both as classes and with `contextlib`.
7. Explain duck typing and structural protocols. Say when each is better than
   inheritance.
8. Organise code into modules and packages, with imports that do not break.

## 2. Why This Matters

Picture a notebook that produced a result once. Now picture a system that
produces that result reliably, every time. Most of the difference between them
is the material in this chapter.

There are three specific reasons.

**Purity decides testability.** A *pure* function's output depends only on its
inputs. You can test it in one line, and you can store (*cache*) its results
for free. Now picture a function that reads a global variable, writes a file,
and changes its argument. You can only test it by building the whole world
around it first. In data pipelines this is not a matter of taste. An impure
step is the usual way a bug in one stage quietly corrupts another stage
({{ch:mle-pipelines}}).

**Type hints catch the errors this field actually makes.** Python will not stop
you from passing a `(batch, seq, dim)` tensor to code that expects
`(batch, dim)`. (A *tensor* is a multi-dimensional array; the brackets list
the size of each dimension.) A *static checker* — a tool that reads your code
without running it — will catch it in one second. Without one, you find out
forty minutes into a training run {{cite:pep484}}.

**Decorators and context managers handle cross-cutting concerns.** These are
jobs that cut across many functions at once: timing, retrying, caching,
logging, and cleaning up resources. They all come up again and again from
{{part:22}} onward. All of them are built with the two tools in
{{sec:5-formal-explanation}}. Every framework you will use is built from these
tools too, so you need them to read framework code.

## 3. Prerequisites

You need {{ch:py-fundamentals}} for the object model, mutability and aliasing.
How a function treats its arguments follows directly from those ideas.

## 4. Intuitive Explanation

### 4.1 Purity is a property worth designing for

A {{term:pure-function}} depends only on its arguments and changes nothing
outside itself:

```python {tier=C name=pure-vs-impure}
def normalise(values, mean, std):        # pure
    return [(v - mean) / std for v in values]

TOTAL = 0
def accumulate(values):                  # impure: reads and writes a global,
    global TOTAL                         # and its result depends on history
    TOTAL += sum(values)
    return TOTAL
```

You can test the first one just by calling it. You can only test the second
after you control `TOTAL`. And it gives different answers for the same inputs.

{{term:side-effect}}s — changes a function makes outside itself — are not
forbidden. A program with no side effects does nothing you could see. The
habit to build is to *concentrate* them. Keep the transformations pure. Push
the file writing, the logging and the changing of data out to the edges. That
is what makes the middle of a pipeline testable.

In plain words: think of a kitchen. The cooking happens at the stove, and
deliveries and rubbish go out the back door. You do not want deliveries
arriving in the middle of the stove.

### 4.2 Classes: use fewer than you think

Programmers coming from Java reach for classes by reflex. Python's culture
does not. For data work, Python's culture is right.

Use a **function** when you turn inputs into outputs. That is most of the time.

Use a **{{term:dataclass}}** when you need to carry around a fixed set of
related fields. It writes the constructor, the repr (the text shown when you
print it) and the equality test for you.

Use a **full class** when you have state that really does change over time, and
behaviour that depends on it. Examples: a model being fitted, a pool of
database connections, a tokeniser that remembers what it has seen.

Here is a warning sign. A class whose only method is `run()`, and whose
constructor just stores its arguments, is really a function. It has just been
made harder to test.

### 4.3 Decorators wrap behaviour around functions

A {{term:decorator}} takes a function and returns a replacement for it:

```python {tier=C name=decorator-shape}
@timed
def train(epochs):
    ...

# is exactly
train = timed(train)
```

That is the whole mechanism. `@timed` is just a short way of writing a
reassignment.

Decorators let you add timing, caching, retries, logging or checking to many
functions without editing any of them. You will see them all the time:
`@property`, `@dataclass`, `@functools.cache`, `@pytest.fixture`,
`@app.get("/predict")` in FastAPI, `@torch.no_grad()`.

### 4.4 Context managers guarantee cleanup

```python {tier=C name=context-manager-shape}
with open("data.csv") as f:
    process(f)
# f is closed here — even if process() raised
```

The guarantee is the whole point. A {{term:context-manager}}'s `__exit__`
method runs on every path out of the `with` block. That includes errors and
early returns. Anything that must be handed back belongs in one: files, locks,
database connections, GPU memory, or a setting you changed for a moment.

In plain words: it is like a library that takes the book back from you at the
door, whether you leave calmly or run out because the fire alarm went off.

## 5. Formal Explanation

### 5.1 Function arguments

Python's system for parameters is richer than most languages'. Each piece has
a specific job.

```python {tier=C name=argument-forms}
def f(pos, /, normal, *args, kwonly, **kwargs):
    ...
```

- `pos` before `/` is **positional-only**. Callers cannot write `pos=`.
- `normal` can be passed either way.
- `*args` gathers any extra positional arguments into a tuple.
- `kwonly` after `*` is **keyword-only**. The caller must name it.
- `**kwargs` gathers any extra keyword arguments into a dict.

The one that matters most in practice is **keyword-only**. Picture a function
with several true/false or number options. When you call it by position, it
is unreadable:

```python {tier=C name=keyword-only-motivation}
train(model, data, True, False, 0.1)         # what are these?
train(model, data, shuffle=True, verbose=False, lr=0.1)   # clear
```

Putting a bare `*` in the signature forces callers to use the second, named
form. It is worth doing for any parameter whose meaning is not obvious from
its value.

> IMPORTANT: Defaults are evaluated **once**, when the function is defined
> ({{ch:py-fundamentals}}). Never use a mutable default. Use `None` and create
> the object inside the function.

### 5.2 Type hints

{{term:type-hint}}s are notes about which types you expect. Python **does not
enforce them**. They are *metadata* — extra information stored in
`__annotations__` — and the interpreter ignores them {{cite:pep484}}.

```python {tier=C name=type-hints}
def batch(items: list[str], size: int = 32) -> list[list[str]]:
    ...

def load(path: str | None = None) -> dict[str, float]:
    ...
```

They earn their place in three ways. A static checker (`mypy`, `pyright`)
finds mismatches before you run anything. Editors can give you real
auto-completion. And they document the agreement between caller and function
in the place most likely to stay up to date.

> WARNING: An annotation is not validation. Call `def f(x: int)` with a string
> and it runs happily, until something fails later — usually somewhere
> unrelated. Sometimes you need checks while the program runs: at the edge of
> an API, or when reading a settings file. Then use a validating library such
> as Pydantic ({{ch:sd-apis-auth}}). It reads the annotations and really does
> check them.

### 5.3 Classes, and the three tiers

```python {tier=C name=three-tiers}
# 1. a function — a transformation
def tokenize(text: str) -> list[str]:
    return text.lower().split()

# 2. a dataclass — grouped data
from dataclasses import dataclass, field

@dataclass
class TrainConfig:
    lr: float = 1e-3
    epochs: int = 10
    tags: list[str] = field(default_factory=list)   # NOT tags: list = []

# 3. a full class — evolving state plus behaviour
class RunningMean:
    def __init__(self) -> None:
        self._n = 0
        self._mean = 0.0

    def update(self, x: float) -> None:
        self._n += 1
        self._mean += (x - self._mean) / self._n     # Welford; see Chapter 9

    @property
    def value(self) -> float:
        return self._mean
```

Look at `field(default_factory=list)` in the dataclass. This is the
mutable-default trap from {{ch:py-fundamentals}} again. If you write
`tags: list = []`, `@dataclass` raises an error. This is one of the few places
where Python protects you from the trap.

*Dunder* methods are the special methods with double underscores on each side.
These are the ones worth knowing for this book:

- `__init__` builds the object.
- `__repr__` gives the debugging output. Always define one.
- `__len__` gives the length.
- `__getitem__` handles indexing. This is what makes a PyTorch `Dataset` work.
- `__call__` lets you call an object like a function. This is how every PyTorch
  `Module` is used.
- `__enter__`/`__exit__` make the object a context manager.

### 5.4 Duck typing and protocols

{{term:duck-typing}} means an object is accepted if it supports the operations
used, whatever its declared type. The name comes from the saying: "if it walks
like a duck and quacks like a duck, it is a duck". Anything with `__len__` and
`__getitem__` works as a sequence. Anything with `read()` works where a file is
expected.

The modern way to make this checkable is a {{term:protocol-term}}:

```python {tier=C name=protocol}
from typing import Protocol

class Estimator(Protocol):
    def fit(self, X, y) -> "Estimator": ...
    def predict(self, X): ...

def evaluate(model: Estimator, X, y) -> float:
    return score(model.predict(X), y)
```

Any object with `fit` and `predict` counts as an `Estimator`. It does not need
to inherit from anything or register anywhere. A static checker confirms the
match by looking at the object's *structure* — which methods it has. This is
how scikit-learn's ecosystem works. It is why estimators written by other
people slot into it without importing anything from scikit-learn.

### 5.5 Composition over inheritance

Programmers coming from Java or C++ reach for *inheritance* — building a class
by extending a parent class — far too often. The reason it causes trouble is
worth understanding, not just remembering as a style rule.

Inheritance ties a subclass to its parent's *implementation* (how it works
inside), not just its *interface* (what it offers to the outside). A subclass
can break when someone changes a parent method that the subclass never even
mentions. That happens because the subclass may rely on the order in which the
parent calls its own methods. This is called the *fragile base class problem*.
You cannot see that tie by reading the subclass's code, and that is what makes
it costly.

*Composition* holds a reference to another object instead of extending it:

```python {tier=C name=composition}
# inheritance: Trainer IS a Logger, and inherits everything it does
class Trainer(Logger):
    def step(self):
        self.log("stepping")        # where is log defined? which override wins?

# composition: Trainer HAS a logger, and uses exactly what it needs
class Trainer:
    def __init__(self, logger):
        self._logger = logger       # any object with .log() works

    def step(self):
        self._logger.log("stepping")
```

The composed version has three advantages. You can test it with a fake logger.
You can swap one implementation for another while the program runs. And it
states what it depends on in the constructor, where a reader will see it. Add a
`Protocol` ({{sec:5-formal-explanation}} above) and you get static checking
too, with no inheritance at all.

In plain words: inheritance is like building your house on top of your
neighbour's foundations. Composition is like borrowing their ladder. If they
change their foundations, your house may crack. If they change their ladder,
you just use a different one.

Inheritance is still the right tool in two situations. First, when a framework
requires it. Subclassing `torch.nn.Module` or `Exception` is how you take part
in those systems ({{ch:dl-forward}}). Second, when there is a real *is-a*
relationship with shared code that varies only at named extension points. That
is called the *template-method pattern*.

The practical test is simple. If you are inheriting to reuse code, rather than
because your class really *is* a kind of the parent, use composition instead.

### 5.6 Modules and packages

A {{term:module-term}} is a `.py` file. A *package* is a folder of them. Each
has its own {{term:namespace}}. Python looks up a name in the **LEGB** order:
Local, Enclosing, Global, Built-in. In plain words: first inside the current
function, then in any function around it, then in the file, then in Python's
own built-in names.

Import conventions {{cite:pep8}}:

```python {tier=C name=import-style}
import numpy as np                    # absolute, aliased by convention
from mypkg.data import load_csv       # absolute, specific
from .utils import clean              # relative, within a package
```

Two rules avoid most import pain. **Prefer absolute imports** (the full path
from the package root). Relative ones break when you run a module directly.
**Never use `from x import *`.** It floods the namespace with names, and you
can no longer tell where a name came from.

> PRODUCTION TIP: A *circular import* is when module A imports B while B
> imports A. It usually means a shared idea belongs in a third module. Moving
> the import inside a function body makes the error go away, but it is a patch,
> not a fix. Pull the shared piece out into its own module instead.

## 6. Mathematical Foundation

### 6.1 What a decorator actually does

Decorator syntax is pure *sugar* — a nicer way to write something you could
already write:

$$
\texttt{@d}\;\;\texttt{def f(): ...}
\qquad\equiv\qquad
\texttt{f = d(f)}
$$ (eq:decorator-equivalence)

So a decorator is anything callable that takes a function and returns a
replacement. Here is the standard shape:

```python {tier=C name=decorator-anatomy}
import functools

def timed(func):
    @functools.wraps(func)                  # preserve identity — see below
    def wrapper(*args, **kwargs):           # accept ANY signature
        start = time.perf_counter()
        result = func(*args, **kwargs)      # call the original
        print(f"{func.__name__}: {time.perf_counter()-start:.4f}s")
        return result
    return wrapper                          # replaces the original
```

`*args, **kwargs` is what lets one decorator wrap functions with any
signature.

`functools.wraps` copies `__name__`, `__doc__`, `__module__` and `__wrapped__`
from the original function onto the wrapper. Without it, the decorated
function calls itself `wrapper`. That breaks documentation tools, debuggers,
and anything that inspects functions — including the way pytest finds tests.
It is not optional.

A decorator that **takes arguments** needs one more layer. That is because
`@retry(times=3)` is a *call*. Its result is then used as the decorator:

$$
\texttt{@d(a)}\;\;\texttt{def f(): ...}
\qquad\equiv\qquad
\texttt{f = d(a)(f)}
$$ (eq:parameterised-decorator)

So there are three nested functions. The outer one takes the parameters. The
middle one takes the function. The inner one does the work.

### 6.2 The context-manager protocol

```python {tier=C name=context-protocol}
class Resource:
    def __enter__(self):
        self.handle = acquire()
        return self.handle            # bound to the `as` name

    def __exit__(self, exc_type, exc_value, traceback):
        release(self.handle)
        return False                  # False => propagate any exception
```

If the block raised an error, `__exit__` receives the details of it. If not,
it receives `None` three times. Its **return value decides whether the
exception carries on upward**. A falsy return lets it carry on. A truthy
return swallows it. If you always return `True`, every exception in the block
quietly disappears. That is almost never what you want.

`contextlib.contextmanager` lets you write the same thing as a generator:

```python {tier=C name=contextlib-form}
from contextlib import contextmanager

@contextmanager
def resource():
    handle = acquire()
    try:
        yield handle          # everything before is __enter__
    finally:
        release(handle)       # everything after is __exit__
```

The `try/finally` is essential. Without it, an error in the block skips the
cleanup completely. That defeats the whole purpose of a context manager.

### 6.3 Why purity enables caching

{{term:memoisation}} means storing a function's results so a repeat call can
reuse them. It is only correct for pure functions, and the reason is exact.
Caching replaces a call with a stored result:

$$
\texttt{cache[args]} \;\longrightarrow\; f(\texttt{args})
$$

This is safe exactly when $f$ is **referentially transparent**. That means
you could replace any call with its result and the program would behave the
same. An impure function fails this test by definition. Its side effects are
part of what the call does, and they do not happen when the result comes from
the cache.

Here is a concrete case. Cache a function that writes to a database, and the
write happens once and then quietly stops happening. `functools.cache` cannot
detect this, and you get no error.

## 7. Implementation

```python {tier=A name=decorators-and-managers}
"""Decorators, context managers, dataclasses and protocols — working code for
each, with the failure modes demonstrated rather than described.
"""
import functools
import time
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict

# --- eq. 14.1: a decorator is just reassignment -----------------------------
def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        wrapper.last_seconds = time.perf_counter() - start
        return result
    wrapper.last_seconds = None
    return wrapper


@timed
def slow_sum(n: int) -> int:
    """Add up the first n integers, slowly and on purpose."""
    return sum(range(n))


slow_sum(2_000_000)
print(f"slow_sum took {slow_sum.last_seconds*1000:.2f} ms")

# --- why functools.wraps matters --------------------------------------------
def naive_decorator(func):
    def wrapper(*a, **k):
        return func(*a, **k)
    return wrapper              # no @wraps


@naive_decorator
def documented(x):
    """This docstring should survive decoration."""
    return x


print(f"\nwithout @wraps: name={documented.__name__!r}, "
      f"doc={documented.__doc__!r}")
print(f"with    @wraps: name={slow_sum.__name__!r}, "
      f"doc={slow_sum.__doc__!r}")
print("Losing __name__ breaks debuggers, docs tools and pytest collection.")

# --- eq. 14.2: a decorator that takes arguments needs three layers ----------
def retry(times: int, exceptions=(Exception,)):
    """Retry a flaky call, with the attempt count reported."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == times:
                        raise
                    print(f"    attempt {attempt} failed ({exc}); retrying")
        return wrapper
    return decorator


calls = {"n": 0}


@retry(times=4, exceptions=(ValueError,))
def flaky():
    calls["n"] += 1
    if calls["n"] < 3:
        raise ValueError("transient")
    return f"succeeded on attempt {calls['n']}"


print(f"\n{flaky()}")

# --- section 6.3: caching is only correct for PURE functions ----------------
@functools.cache
def pure_square(n: int) -> int:
    return n * n


side_effects = []


@functools.cache
def impure_log(n: int) -> int:
    side_effects.append(n)          # a side effect, silently cached away
    return n * n


for _ in range(5):
    pure_square(7)
    impure_log(7)

print(f"\npure_square called 5 times, cache info: {pure_square.cache_info()}")
print(f"impure_log called 5 times, side effects recorded: {side_effects}")
print("The side effect happened ONCE. Caching silently changed behaviour —")
print("which is why memoisation requires referential transparency.")

# --- context managers, both forms -------------------------------------------
class Timer:
    """Class form: __enter__ / __exit__."""

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_value, tb):
        self.elapsed = time.perf_counter() - self.start
        # Returning a falsy value lets any exception propagate.
        return False


with Timer() as t:
    sum(range(500_000))
print(f"\nclass-based timer: {t.elapsed*1000:.2f} ms")


@contextmanager
def temporary_setting(store: dict, key: str, value):
    """Generator form: everything before yield is enter, after is exit."""
    missing = object()
    previous = store.get(key, missing)
    store[key] = value
    try:
        yield store
    finally:
        # The finally is essential: without it an exception skips the restore.
        if previous is missing:
            del store[key]
        else:
            store[key] = previous


config = {"mode": "train"}
with temporary_setting(config, "mode", "eval"):
    print(f"inside the block : {config}")
print(f"after the block  : {config}")

# ...and it restores correctly even when the block raises.
try:
    with temporary_setting(config, "mode", "debug"):
        raise RuntimeError("boom")
except RuntimeError:
    pass
print(f"after an exception: {config}   <- still restored")

# --- dataclasses -------------------------------------------------------------
@dataclass
class TrainConfig:
    lr: float = 1e-3
    epochs: int = 10
    # A mutable default MUST use default_factory; a bare [] is a TypeError.
    tags: list[str] = field(default_factory=list)


cfg = TrainConfig(lr=3e-4, tags=["baseline"])
print(f"\n{cfg}")
print(f"as a dict: {asdict(cfg)}")
print(f"equality is by value: {TrainConfig() == TrainConfig()}")

try:
    @dataclass
    class Broken:
        items: list = []          # the trap of Chapter 13
except ValueError as exc:
    print(f"\ndataclass rejects a mutable default: {str(exc)[:64]}...")

# --- duck typing and protocols ----------------------------------------------
from typing import Protocol


class Scorer(Protocol):
    def score(self, y_true, y_pred) -> float: ...


class Accuracy:
    def score(self, y_true, y_pred) -> float:
        return sum(a == b for a, b in zip(y_true, y_pred)) / len(y_true)


class MeanAbsoluteError:
    def score(self, y_true, y_pred) -> float:
        return sum(abs(a - b) for a, b in zip(y_true, y_pred)) / len(y_true)


def report(scorers: list[Scorer], y_true, y_pred) -> None:
    for s in scorers:
        print(f"  {type(s).__name__:<20} {s.score(y_true, y_pred):.4f}")


print("\nprotocol-based dispatch — neither class inherits from anything:")
report([Accuracy(), MeanAbsoluteError()], [1, 0, 1, 1], [1, 0, 0, 1])

# --- __call__ makes an instance behave like a function ----------------------
class Scaler:
    """This is exactly the shape of a PyTorch Module (Part VI)."""

    def __init__(self, factor: float) -> None:
        self.factor = factor

    def __call__(self, xs):
        return [x * self.factor for x in xs]

    def __repr__(self) -> str:
        return f"Scaler(factor={self.factor})"


double = Scaler(2.0)
print(f"\n{double} applied to [1, 2, 3]: {double([1, 2, 3])}")
print(f"callable(double) = {callable(double)}")
```

## 8. Practical Example

What this chapter is really about is a small, well-organised module. The
example below has the shape that almost every data-processing part of this book
takes.

```python {tier=A name=well-structured-module}
"""A feature-pipeline component built the way the rest of the book will.

Pure transformations in the middle, side effects at the edges, configuration in
a dataclass, cross-cutting concerns in decorators, and a protocol so that
alternative implementations drop in without inheritance.
"""
from __future__ import annotations

import functools
import time
from dataclasses import dataclass, field
from typing import Protocol

# ---------------------------------------------------------------- decorators

def instrumented(func):
    """Record call count and cumulative time — a cross-cutting concern kept
    out of the transformation logic itself."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        out = func(*args, **kwargs)
        wrapper.calls += 1
        wrapper.seconds += time.perf_counter() - start
        return out
    wrapper.calls = 0
    wrapper.seconds = 0.0
    return wrapper


# ------------------------------------------------------------------ protocol

class Transform(Protocol):
    """Anything with this shape can go in a pipeline. No base class needed."""

    def fit(self, rows: list[dict]) -> "Transform": ...
    def apply(self, row: dict) -> dict: ...


# ----------------------------------------------------------------- transforms

@dataclass
class Standardise:
    """Centre and scale one numeric column. State is learned in fit()."""

    column: str
    mean_: float | None = None
    std_: float | None = None

    def fit(self, rows: list[dict]) -> "Standardise":
        values = [r[self.column] for r in rows if r.get(self.column) is not None]
        n = len(values)
        self.mean_ = sum(values) / n
        var = sum((v - self.mean_) ** 2 for v in values) / max(n - 1, 1)
        self.std_ = var ** 0.5 or 1.0
        return self

    @instrumented
    def apply(self, row: dict) -> dict:
        if self.mean_ is None:
            raise RuntimeError("Standardise.apply called before fit")
        out = dict(row)                       # never mutate the caller's row
        v = row.get(self.column)
        out[self.column] = None if v is None else (v - self.mean_) / self.std_
        return out


@dataclass
class OneHot:
    """Expand a categorical column into indicator columns."""

    column: str
    categories_: list[str] = field(default_factory=list)

    def fit(self, rows: list[dict]) -> "OneHot":
        self.categories_ = sorted({r[self.column] for r in rows
                                   if r.get(self.column) is not None})
        return self

    @instrumented
    def apply(self, row: dict) -> dict:
        out = {k: v for k, v in row.items() if k != self.column}
        for c in self.categories_:
            out[f"{self.column}={c}"] = int(row.get(self.column) == c)
        return out


# ------------------------------------------------------------------ pipeline

@dataclass
class Pipeline:
    steps: list[Transform]

    def fit(self, rows: list[dict]) -> "Pipeline":
        # Each step is fitted on the output of the previous one.
        current = rows
        for step in self.steps:
            step.fit(current)
            current = [step.apply(r) for r in current]
        return self

    def apply(self, rows: list[dict]) -> list[dict]:
        for step in self.steps:
            rows = [step.apply(r) for r in rows]
        return rows


# ---------------------------------------------------------------------- usage

TRAIN = [
    {"age": 25, "city": "london", "score": 1},
    {"age": 40, "city": "leeds", "score": 0},
    {"age": 35, "city": "london", "score": 1},
    {"age": 50, "city": "bristol", "score": 0},
    {"age": None, "city": "leeds", "score": 1},
]
TEST = [{"age": 30, "city": "london", "score": 1},
        {"age": 45, "city": "cardiff", "score": 0}]   # unseen category

pipeline = Pipeline([Standardise("age"), OneHot("city")]).fit(TRAIN)

print("fitted state:")
print(f"  Standardise: mean={pipeline.steps[0].mean_:.2f}, "
      f"std={pipeline.steps[0].std_:.2f}")
print(f"  OneHot     : {pipeline.steps[1].categories_}")

print("\ntransformed test rows:")
for row in pipeline.apply(TEST):
    age = row["age"]
    print(f"  age={age if age is None else round(age, 3):<7} "
          f"{ {k: v for k, v in row.items() if k.startswith('city=')} }")

print("\nNote the unseen category 'cardiff' becomes all zeros rather than")
print("raising — a deliberate choice, and one that must be tested (Ch. 20).")

# The input was never mutated: transformations are pure with respect to caller
# state, which is what makes them safe to reuse and reorder.
print(f"\noriginal TEST unchanged: {TEST[0]}")
assert TEST[0] == {"age": 30, "city": "london", "score": 1}

print(f"\ninstrumentation, collected by the decorator without the transform "
      f"knowing:")
for step in pipeline.steps:
    fn = step.apply
    print(f"  {type(step).__name__:<14} {fn.calls:>3} calls, "
          f"{fn.seconds*1e6:>7.1f} us total")
```

## 9. Common Mistakes

**Mutable default arguments.** This was covered in {{ch:py-fundamentals}}. It
is worth repeating because it comes back in dataclass fields, where
`default_factory` is required.

**Leaving out `functools.wraps`.** The decorated function loses its name and
docstring. That breaks inspection, documentation, and pytest.

**Returning `True` from `__exit__`.** It quietly swallows every exception in
the block.

**Leaving out `try/finally` in a `@contextmanager`.** The cleanup is skipped
exactly when it matters most: when an error happens.

**Caching an impure function.** The side effects stop happening after the
first call, with no error.

**Writing a class where a function would do.** If it has one method and a
constructor that only stores arguments, it is a function with extra steps.

**Believing type hints are enforced.** They are not. Run a checker in CI (the
automatic checks that run on every change), and use a validating library at
the edges where data comes in.

**Changing an argument inside a transformation.** The caller's data changes
under their feet. Copy first, as `Standardise.apply` does above.

**`from module import *`.** You can no longer tell where a name came from.

**Deep inheritance hierarchies.** Composition and protocols solve almost every
problem people reach for inheritance to solve, with less tight coupling.

## 10. Connection to Previous Chapters

{{ch:py-fundamentals}} set up the object model, which explains how arguments
are passed. It introduced the mutable-default trap that comes back here in
dataclass fields. And it covered the exception handling that `__exit__` works
with.

Looking ahead within Part II: {{ch:py-environments}} packages the modules of
{{sec:5-formal-explanation}} into projects you can install.
{{ch:py-engineering}} tests them. It uses `@pytest.fixture` — a decorator —
and uses type checking as a form of static analysis.

Beyond Part II: the `fit`/`apply` protocol in {{sec:8-practical-example}} is
scikit-learn's interface, set out formally in {{ch:mle-pipelines}}. `__call__`
is how every PyTorch module is run ({{ch:dl-forward}}), and
`__len__`/`__getitem__` is the `Dataset` interface. Decorators appear as
`@torch.no_grad()`, as FastAPI route handlers ({{ch:sd-apis-auth}}), and as
retry logic for unreliable APIs ({{ch:sd-fault-tolerance}}). Context managers
appear wherever a resource must be handed back.

The style follows {{cite:pep8}}. The annotations follow {{cite:pep484}}.

## 11. Exercises

**Beginner**

1. Write a pure function that converts Celsius to Fahrenheit. Write an impure
   one that also logs each conversion to a global list. Say which is easier to
   test, and why.
2. Write a function with one positional-only, one normal, and one
   keyword-only parameter. Then call it correctly.
3. Add type hints to a function that takes a list of strings and an integer,
   and returns a dict from string to float.
4. Turn a class with two fields and a repr into a `dataclass`.
5. Use `contextlib.contextmanager` to write a context manager that prints a
   message on entry and on exit.

**Intermediate**

6. Write a `@log_calls` decorator that records arguments and return values,
   using `functools.wraps`. Show what breaks without it.
7. Write a decorator that takes a parameter — `@repeat(3)` — and explain the
   three nested functions.
8. Write a context manager that changes the working directory and then
   restores it. It must restore it correctly when an error happens too.
9. Define a `Protocol` with two methods, and two unrelated classes that satisfy
   it. Check this with a type checker if you have one.
10. Explain why `@dataclass` rejects `items: list = []` but plain classes do
    not.
11. Add a `Transform` to the pipeline in {{sec:8-practical-example}}. It should
    clip a numeric column to a range learned during fitting.

**Advanced**

12. Write a decorator that caches results for a limited time (a
    *time-to-live*). Explain what makes it safe or unsafe compared with
    `functools.cache`.
13. Write a context manager that also works as a decorator, as
    `contextlib.ContextDecorator` does. Explain how it works.
14. Explain what `functools.wraps` copies. Explain why `__wrapped__` in
    particular matters for inspecting functions.
15. Give a case where inheritance really is the right tool rather than
    composition. Justify it.
16. Write a decorator that checks arguments against their type hints while the
    program runs, using `typing.get_type_hints`. Discuss what it costs in
    speed.

**Implementation**

17. Build a `Pipeline` that supports `fit_apply`, saves its fitted state to
    JSON, and loads it back. Check that a round trip gives the same result.
18. Write a `@retry` decorator with *exponential backoff* (waiting longer after
    each failure) and *jitter* (a little randomness in the wait)
    ({{ch:py-io-apis-sql}}). Test it on a function that fails a set number of
    times.
19. Take one of your own functions that has side effects. Split it into a pure
    core and a thin impure shell around it. Write tests for the core that need
    no setup.
20. Measure the extra time a decorator adds to a trivial function called a
    million times. Say when that cost would matter.

**Reasoning**

21. Python does not enforce type hints. Argue for and against enforcing them
    at run time by default.
22. The pipeline above returns all-zero indicators for a category it has never
    seen, instead of raising an error. Argue both positions. Say what you
    would do differently when training a model versus when serving it to
    users.

## 12. Chapter Summary

Pure functions depend only on their inputs and change nothing outside
themselves. That makes them testable in one line and safe to cache. Side
effects cannot be avoided, but you should gather them at the edges and keep
the transformations in the middle pure.

Python's parameter system supports positional-only, keyword-only, `*args` and
`**kwargs`. Keyword-only parameters are worth using for any option whose
meaning is not clear from its value. Defaults are evaluated once, when the
function is defined. So mutable defaults are a trap — including in dataclass
fields, where `default_factory` is required.

Type hints are metadata, not enforcement. They pay for themselves through
static checking, editor support, and documentation that stays current. Checks
while the program runs need a library that reads the hints on purpose.

Choose a function for a transformation, a dataclass for a group of fields, and
a full class only for state that really changes over time. A class with one
method is a function made harder to test.

A decorator is something callable that takes a function and returns a
replacement. `@d` means exactly `f = d(f)`. Always use `functools.wraps`.
Decorators with parameters need three nested layers, because `@d(a)` means
`d(a)(f)`.

Context managers guarantee cleanup on every way out of a block. In the
generator form, the `try/finally` is essential. If `__exit__` returns a truthy
value, it silently swallows exceptions.

Duck typing accepts any object that supports the operations used. `Protocol`
makes that checkable by structure, without inheritance. That is why
scikit-learn's `fit`/`predict` interface works across unrelated libraries.
