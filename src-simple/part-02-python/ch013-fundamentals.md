---
id: py-fundamentals
number: 13
part: II
tier: focused
status: reviewed
requires: [math-notation]
provides: [mutability, aliasing, shallow-copy, python-object-model,
           comprehension, iterator, generator, lazy-evaluation, truthiness]
citations: [pep8]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain Python's *object model*: names are attached to objects, and
   assignment never copies anything.
2. Predict whether an operation changes (*mutates*) an object or makes a new
   one. Follow *aliasing* — two names for one object — through function calls.
3. Explain the mutable-default-argument trap, and avoid it.
4. Tell a shallow copy from a deep copy, and know when you need each.
5. Write comprehensions easily, and know when a plain loop is clearer.
6. Explain lazy evaluation. Use generators to process data larger than your
   computer's memory.
7. Apply Python's truthiness rules, and spot where they cause bugs.
8. Handle exceptions at the right level of detail. Say why a bare `except` is
   almost always wrong.

## 2. Why This Matters

This chapter assumes you can already program. It will not teach you what a
loop is. Its job is to cover the few things about Python that surprise people
coming from other languages again and again. These things cause bugs that do
not announce themselves. The program does not crash; it just quietly gives the
wrong answer.

Almost all of these surprises come from one design choice: **Python names are
references to objects, and assignment binds names rather than copying
values.** A *reference* is a pointer to where an object lives. Some languages
use *value semantics*: every variable holds its own copy of the data. In those
languages, passing a list to a function behaves the same as passing a whole
number. In Python it does not. You will not see the difference until a
function you called quietly changes data you thought was yours alone.

The second theme is *laziness*: producing values only when they are needed.
Data in this book will often be larger than your computer's memory. The
difference between a program that works and one that crashes is often just
this: did you build a full list, or did you hand out values one at a time from
a generator?

The third theme is that Python is slow, and knowing *why* tells you what to do
about it. Every operation has to check types while the program runs (*dynamic
type dispatch*). Every integer is a separate object stored on the *heap*, the
general memory area. The interpreter adds about tens of nanoseconds of extra
work to each operation. A nanosecond is a billionth of a second. That is fine
when Python is just coordinating work. It is a disaster inside an *inner loop*
that runs millions of times. That problem is the whole reason for
{{ch:py-numpy}}.

## 3. Prerequisites

You need programming experience in some language. You also need
{{ch:math-notation}} for the notation used in code comments and docstrings
(the text descriptions written inside functions).

You do not need to know Python already.

## 4. Intuitive Explanation

### 4.1 Names are labels, not boxes

Most people bring a mental picture from C, Java or Go. In that picture, a
variable is a box that holds a value, and assignment puts a value in the box.
Python does not work that way. If you keep the wrong picture, you will make
wrong predictions with full confidence.

In Python, **objects live somewhere, and names are labels stuck to them.**
Assignment moves a label. It never copies the thing the label is stuck to.

Think of a name tag at a party. Writing "Sam" on a second tag and sticking it
on the same person does not create a second person.

```text
a = [1, 2, 3]        a ──▶ [1, 2, 3]
b = a                a ──▶ [1, 2, 3] ◀── b     (one object, two labels)
b.append(4)          a ──▶ [1, 2, 3, 4] ◀── b  (both see it)
b = [9]              a ──▶ [1, 2, 3, 4]        (b's label moved)
                     b ──▶ [9]
```

Two operations look alike but are completely different. `b.append(4)`
**changes the object** that both names point to. `b = [9]` **moves the name**
`b` to a new object and leaves the old object alone. You can see the first
change through `a`. You cannot see the second.

### 4.2 Mutability decides whether this matters

Suppose no object could ever be changed. Then aliasing would be invisible. You
could never tell whether two names shared one object or had two equal ones.
{{term:mutability}} — whether an object can be changed in place — is what
makes it matter.

{#tbl:mutability caption="Which built-in types can be changed in place. The immutable column is safe to alias freely; the mutable column is where the surprises live."}

| Immutable | Mutable |
|---|---|
| `int`, `float`, `bool`, `complex` | `list` |
| `str`, `bytes` | `dict` |
| `tuple`, `frozenset` | `set` |
| `None` | most user-defined classes |

The immutable types on the left can never change, so sharing them is safe. The
mutable types on the right can change, so sharing them can surprise you.

This explains the behaviour that puzzles newcomers most:

```python {tier=C name=mutability-contrast}
def add_one(n):        # n is an int — immutable
    n += 1             # rebinds the local name; caller unaffected
    return n

def append_one(xs):    # xs is a list — mutable
    xs.append(1)       # mutates the caller's object
```

Nothing inconsistent is happening here. Both functions receive a reference to
the caller's object. The first function moves its own local name to a new
object, so the caller sees nothing. The second changes the shared object, so
the caller sees the change. What differs is the type of the object, not the
way the function was called.

### 4.3 Comprehensions

A {{term:comprehension}} is a short way to build a collection. It replaces the
pattern "make an empty list, loop, append":

```python {tier=C name=comprehension-forms}
squares = []                      # the loop form
for x in range(10):
    if x % 2 == 0:
        squares.append(x ** 2)

squares = [x ** 2 for x in range(10) if x % 2 == 0]   # the comprehension
```

You read one from left to right: *what to produce*, *what to loop over*, *what
to keep*. There are four forms: list `[]`, set `{}`, dict `{k: v}`, and
generator `()`. The generator form matters most for large data. It produces
values on demand instead of building the whole result in memory first.

Use a comprehension when it fits on one line and reads cleanly. Suppose it
needs two conditions, a nested loop, and an inline if-else (a *ternary*). Then
write a normal loop instead. A comprehension is not good just because it is a
comprehension.

### 4.4 Laziness

These two lines differ by one bracket. That bracket is the difference between
a program that runs and one that runs out of memory:

```python {tier=C name=lazy-vs-eager}
total = sum([line_length(l) for l in open("huge.txt")])   # builds a full list
total = sum(line_length(l) for l in open("huge.txt"))     # streams, one at a time
```

The first line builds every value in a full list, then adds them up. The
second hands out values one at a time and throws each away after use. On a
hundred-gigabyte file, the first fails and the second does not.

In plain words: the first is like printing a whole phone book to count the
names. The second is like reading the names off a screen one by one.

This idea is called {{term:lazy-evaluation}}: work is done only at the moment
its result is needed. It is the reason {{term:generator}}s exist.

## 5. Formal Explanation

### 5.1 The object model

Every value in Python is an object with three properties:

- **Identity** — its address in memory. It stays fixed for the object's whole
  life. `id()` returns it. You compare identities with `is`.
- **Type** — what kind of object it is. It is fixed when the object is created.
  `type()` returns it.
- **Value** — the data itself. Whether it can change depends on the type. You
  compare values with `==`.

A name is an entry in a {{term:namespace}} — a lookup table from names to
objects. The entry holds a reference to an object. Here is what follows:

$$
\texttt{a = b} \;\Longrightarrow\; \texttt{a is b} \;\text{is True}
$$ (eq:assignment-aliases)

Assignment creates an alias, a second name for the same object. It never
copies.

> IMPORTANT: `is` compares identity, `==` compares value. They give the same
> answer often enough to hide the difference, and then they disagree at the
> worst moment. Use `==` for values. Keep `is` for `None`, `True` and `False`.
> These are *singletons* — there is only ever one of each — so checking
> identity is exactly what you want.

### 5.2 Function arguments

Python passes arguments *by object reference*. This is sometimes called
*call-by-sharing*. Inside the function, the parameter name is a new label
stuck to the same object the caller passed in.

So:

- **Rebinding a parameter** (`x = something`) only affects the local name
  inside the function.
- **Changing the object** (`x.append(...)`, `x[0] = ...`) is visible to the
  caller.

The most important example of this is the **mutable default argument**:

```python {tier=C name=mutable-default-trap}
def collect(item, into=[]):     # WRONG
    into.append(item)
    return into
```

The default value is created **once**, when Python defines the function. It
is not created fresh on each call. Every call that leaves out `into` shares the
same list. That list keeps growing across calls, forever. The fix is a
standard pattern:

```python {tier=C name=mutable-default-fix}
def collect(item, into=None):
    if into is None:
        into = []
    into.append(item)
    return into
```

You use `None` as the default and create a new list inside the function, so
each call gets its own.

> WARNING: This is the single most common Python bug that slips past code
> review. The function looks correct, and it behaves correctly the first time
> you call it. Linters — tools that scan code for likely mistakes — catch it.
> Run one ({{ch:py-engineering}}).

### 5.3 Copying

There are three levels of copying. Picking the wrong one is a real source of
bugs:

$$
\text{alias} \subset \text{shallow copy} \subset \text{deep copy}
$$ (eq:copy-levels)

- **Alias** (`b = a`) — one object, two names.
- **{{term:shallow-copy}}** (`a.copy()`, `list(a)`, `a[:]`) — a new outer
  container holding the *same* elements. If you change one of those elements,
  the change is still shared.
- **Deep copy** (`copy.deepcopy(a)`) — makes new copies of everything, all the
  way down. It is correct, and it is slow.

For a flat list of values that cannot change, a shallow copy is enough. For
nested structures it is not. Think of a list of lists, a dict of dicts, or a
settings object. There, a shallow copy fails without any warning.

In plain words: a shallow copy is a new folder holding the same sheets of
paper. Write on a sheet, and it changes in both folders.

### 5.4 Truthiness

Python lets you use any object where it expects true or false. Values that
count as false are called *falsy*:

$$
\texttt{False},\; \texttt{None},\; 0,\; 0.0,\; \texttt{""},\; [\,],\; \{\},\; ()
$$ (eq:falsy)

Everything else counts as true (*truthy*).

This makes `if items:` a natural way to say "if there are any items". It also
creates a real danger:

```python {tier=C name=truthiness-trap}
def apply_discount(price, discount=None):
    if not discount:            # WRONG: 0.0 is falsy
        discount = DEFAULT_DISCOUNT
    return price * (1 - discount)
```

Suppose someone sets a discount of `0.0` on purpose. Python cannot tell that
apart from "no discount given", so it quietly replaces it. The fix is to test
for exactly the condition you mean: `if discount is None:`.

> IMPORTANT: This pattern comes up again and again in data work. A measured
> value of zero, an empty result, and a missing field are three different
> things. Truthiness squashes them into one. Whenever the difference matters —
> and in data it usually does — test for the exact case. {{ch:py-pandas}} meets
> the same problem again with `NaN` ("not a number", the marker for missing
> values).

### 5.5 Iterators and generators

An {{term:iterator}} is an object that hands out values one at a time. It has
two methods, `__iter__` and `__next__`. When it runs out, it raises
`StopIteration`. A `for` loop is just a convenient way to drive an iterator.

Iterators are **used up after one pass**. This catches people out:

```python {tier=C name=iterator-exhaustion}
squares = (x**2 for x in range(5))
print(list(squares))    # [0, 1, 4, 9, 16]
print(list(squares))    # []  — already exhausted
```

A {{term:generator}} is the easy way to write an iterator. It is a function
that contains `yield`. At each `yield` it pauses and hands out a value. On the
next request it picks up where it left off.

```python {tier=C name=generator-basic}
def read_records(path):
    with open(path) as f:
        for line in f:                  # files are themselves iterators
            record = parse(line)
            if record.is_valid:
                yield record            # one at a time, constant memory
```

Memory use is $O(1)$ in the number of records, rather than $O(n)$. In plain
words: the memory needed stays the same however many records there are,
instead of growing with them. For the datasets in {{part:3}} onward, that is
often the difference between possible and impossible.

### 5.6 Exceptions

Python's habit is *easier to ask forgiveness than permission*. You try the
operation and handle the failure. You do not check every condition first.

```python {tier=C name=eafp}
try:
    value = config["timeout"]
except KeyError:
    value = DEFAULT_TIMEOUT
```

Two rules matter.

**Catch the narrowest exception that could happen.** A bare `except:` catches
everything. That includes `KeyboardInterrupt` and `SystemExit`. So pressing
Ctrl-C silently does nothing, and real programming errors get hidden as if
they were expected.

**Never silence an exception without recording it.** `except Exception: pass`
is how a system fails invisibly for six months.

## 6. Mathematical Foundation

### 6.1 Why Python is slow, quantified

If you understand where the cost comes from, you know what to do about it. The
reason is not mysterious.

Adding two integers in C is one machine instruction. That takes roughly a
nanosecond. Adding two integers in Python takes several steps. Python looks
up the names in a dictionary. It checks the types. It sends the work to the
`int.__add__` code. It creates a new object on the heap for the result,
because integers cannot be changed in place. And it updates *reference
counts*, the tally of how many names point at each object.

All of that takes about **50-100 nanoseconds**. That is a factor of 50 or more
slower.

Here is what that means for a loop over $n$ elements:

$$
T_{\text{Python}} \approx n \cdot c_{\text{interp}},
\qquad
T_{\text{NumPy}} \approx c_{\text{call}} + n \cdot c_{\text{machine}}
$$ (eq:loop-cost)

Here $c_{\text{interp}} \approx 50\text{-}100$ ns is the cost of one step in
the interpreter, and $c_{\text{machine}} \approx 1$ ns is the cost of one step
in compiled code. The fixed cost of making the call, $c_{\text{call}}$, is a
few microseconds (millionths of a second). So:

- For small $n$, the fixed cost dominates. Plain Python may actually win.
- For large $n$, the ratio gets close to
  $c_{\text{interp}}/c_{\text{machine}} \approx 50\text{-}100\times$.

In plain words: compiled code is like paying a delivery fee and then getting
goods cheaply. For a tiny order the fee is all you notice. For a big order the
cheap price per item wins.

{{sec:7-implementation}} measures this. The crossover point is usually around
a few hundred elements.

> IMPORTANT: This is the whole argument of {{ch:py-numpy}}, stated in numbers.
> Fast Python is Python where the loops happen inside compiled code. Python's
> job is to arrange the data and make the calls.

### 6.2 Complexity of the built-in types

If you choose the wrong container, a *linear* algorithm (time grows in step
with the data) can become a *quadratic* one (time grows with the square of the
data). And the code looks exactly the same.

{#tbl:complexity caption="Average-case complexity of common operations. The membership-test row is the one that most often turns an O(n) algorithm into O(n²)."}

| Operation | `list` | `dict` / `set` |
|---|---|---|
| index / key lookup | $O(1)$ | $O(1)$ |
| membership `x in c` | $O(n)$ | $O(1)$ |
| append / insert-at-end | $O(1)$ amortised | $O(1)$ |
| insert / delete at front | $O(n)$ | $O(1)$ |
| iteration | $O(n)$ | $O(n)$ |

The classic mistake:

```python {tier=C name=membership-quadratic}
seen = []                       # O(n) membership
for item in items:              # n iterations
    if item not in seen:        # => O(n^2) overall
        seen.append(item)
```

Change `seen = []` to `seen = set()` and it becomes $O(n)$. A list checks
membership by looking at every item. A set jumps straight to the answer. On a
million items, that is the difference between a fraction of a second and
several hours.

*Amortised* $O(1)$ for `append` means this. Now and then a single append costs
$O(n)$, when the list has to grow its storage space and move everything. But
averaged over many appends, the cost per append is constant. If you need to
delete or insert at the *front*, use `collections.deque`. It is $O(1)$ at both
ends.

## 7. Implementation

```python {tier=A name=object-model-and-cost}
"""Python's object model, its traps, and its cost model — all measured.
"""
import copy
import sys
import time

# --- eq. 13.1: assignment aliases, it does not copy -------------------------
a = [1, 2, 3]
b = a
print(f"a is b            : {a is b}")
b.append(4)
print(f"after b.append(4) : a = {a}   <- a changed too")
b = [9]
print(f"after b = [9]     : a = {a}, b = {b}   <- rebinding did not")

# Immutable objects cannot show this, because they cannot be mutated at all.
s = "hello"
t = s
t += " world"                     # creates a NEW string; s is untouched
print(f"strings           : s = {s!r}, t = {t!r}")

# --- the mutable default argument trap --------------------------------------
def collect_broken(item, into=[]):
    into.append(item)
    return into


def collect_fixed(item, into=None):
    if into is None:
        into = []
    into.append(item)
    return into


print(f"\nbroken: {collect_broken('a')} {collect_broken('b')} "
      f"{collect_broken('c')}   <- accumulates across calls")
print(f"fixed : {collect_fixed('a')} {collect_fixed('b')} "
      f"{collect_fixed('c')}   <- fresh each time")
print(f"the default is bound once, at definition: "
      f"{collect_broken.__defaults__}")

# --- eq. 13.2: three levels of copying --------------------------------------
original = [[1, 2], [3, 4]]
alias = original
shallow = copy.copy(original)          # or list(original), or original[:]
deep = copy.deepcopy(original)

original[0].append(99)                 # mutate a NESTED element

print(f"\nafter mutating a nested element of the original:")
print(f"  original : {original}")
print(f"  alias    : {alias}      <- same object")
print(f"  shallow  : {shallow}      <- new outer list, SHARED inner lists")
print(f"  deep     : {deep}            <- fully independent")
assert shallow[0] is original[0] and deep[0] is not original[0]

# --- truthiness, and where it bites -----------------------------------------
print(f"\n{'value':>10} {'truthy?':>9}")
for v in (0, 0.0, "", [], {}, None, False, "0", [0], 0.1):
    print(f"{v!r:>10} {bool(v):>9}")

DEFAULT_DISCOUNT = 0.10


def price_broken(price, discount=None):
    if not discount:                   # 0.0 is falsy!
        discount = DEFAULT_DISCOUNT
    return price * (1 - discount)


def price_fixed(price, discount=None):
    if discount is None:
        discount = DEFAULT_DISCOUNT
    return price * (1 - discount)


print(f"\ncustomer explicitly gets a 0% discount on a price of 100:")
print(f"  broken: {price_broken(100, 0.0):.2f}   <- silently applied 10%")
print(f"  fixed : {price_fixed(100, 0.0):.2f}  <- correct")

# --- iterators are consumed once --------------------------------------------
gen = (x**2 for x in range(5))
print(f"\nfirst  list(gen): {list(gen)}")
print(f"second list(gen): {list(gen)}   <- exhausted, silently empty")

# --- generators use constant memory -----------------------------------------
n = 2_000_000
eager = [x * 2 for x in range(n)]
lazy = (x * 2 for x in range(n))
print(f"\nlist of {n:,} ints : {sys.getsizeof(eager)/1e6:>8.2f} MB")
print(f"equivalent generator: {sys.getsizeof(lazy)/1e6:>8.6f} MB")
print(f"both sum to the same value: {sum(lazy) == sum(eager)}")
del eager

# --- eq. 13.3: the interpreter's per-operation cost -------------------------
print("\n" + "=" * 66)
print("why Python is slow: per-operation interpreter overhead")
print("=" * 66)

import numpy as np

print(f"{'n':>10} {'python loop':>14} {'numpy':>12} {'speedup':>10}")
for n in (100, 1_000, 100_000, 2_000_000):
    xs = list(range(n))
    arr = np.arange(n)

    t0 = time.perf_counter()
    total_py = 0
    for x in xs:
        total_py += x * 2
    t_py = time.perf_counter() - t0

    t0 = time.perf_counter()
    total_np = int((arr * 2).sum())
    t_np = time.perf_counter() - t0

    assert total_py == total_np
    print(f"{n:>10,} {t_py*1e3:>12.3f}ms {t_np*1e3:>10.3f}ms "
          f"{t_py/max(t_np,1e-9):>9.1f}x")

print("\nAt small n the fixed call overhead dominates and NumPy can lose.")
print("At large n the ratio approaches the interpreter overhead itself.")

# --- table 13.2: container choice changes the complexity class --------------
print("\n" + "=" * 66)
print("membership testing: list is O(n), set is O(1)")
print("=" * 66)
print(f"{'items':>9} {'list (s)':>11} {'set (s)':>10} {'ratio':>9}")
for n in (1_000, 4_000, 16_000):
    items = list(range(n)) * 2

    t0 = time.perf_counter()
    seen_list = []
    for it in items:
        if it not in seen_list:
            seen_list.append(it)
    t_list = time.perf_counter() - t0

    t0 = time.perf_counter()
    seen_set, out = set(), []
    for it in items:
        if it not in seen_set:
            seen_set.add(it)
            out.append(it)
    t_set = time.perf_counter() - t0

    assert seen_list == out
    print(f"{n:>9,} {t_list:>11.4f} {t_set:>10.4f} "
          f"{t_list/max(t_set,1e-9):>8.0f}x")
print("\nQuadrupling n roughly sixteen-folds the list time and quadruples")
print("the set time — the signature of O(n^2) against O(n).")
```

## 8. Practical Example

The classic use of generators is reading a file too large to fit in memory, a
little at a time. This example also shows how generators chain together into a
*pipeline*, where each stage feeds the next.

```python {tier=A name=streaming-pipeline}
"""A generator pipeline: parse, filter, aggregate — in constant memory.

Each stage yields to the next, so at most one record exists at a time no matter
how large the input. This is the shape most data-ingestion code should have.
"""
import io
import json
from collections import Counter

# Stand in for a file too large to load; a real one would be open(path).
RAW = "\n".join(
    json.dumps({"user": f"u{i % 7}", "event": ["click", "view", "buy"][i % 3],
                "amount": (i % 13) * 1.5})
    for i in range(10_000)
)


def read_lines(handle):
    """Stage 1: yield lines. Files are already iterators; this makes it explicit."""
    for line in handle:
        line = line.strip()
        if line:
            yield line


def parse_json(lines):
    """Stage 2: decode, skipping malformed records rather than crashing."""
    for lineno, line in enumerate(lines, start=1):
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            # Narrow exception, and the failure is recorded rather than hidden.
            print(f"  skipping malformed line {lineno}")


def only_purchases(records):
    """Stage 3: filter."""
    for r in records:
        if r.get("event") == "buy":
            yield r


def summarise(records):
    """Stage 4: aggregate. This is the only stage that accumulates."""
    totals, counts = Counter(), Counter()
    for r in records:
        totals[r["user"]] += r["amount"]
        counts[r["user"]] += 1
    return totals, counts


# The pipeline is assembled but nothing has executed yet — generators are lazy.
handle = io.StringIO(RAW)
pipeline = only_purchases(parse_json(read_lines(handle)))
print(f"pipeline object: {type(pipeline).__name__}  <- nothing computed yet")

totals, counts = summarise(pipeline)      # execution happens here

print(f"\n{'user':>6} {'purchases':>11} {'total':>10} {'mean':>9}")
for user in sorted(totals):
    print(f"{user:>6} {counts[user]:>11} {totals[user]:>10.2f} "
          f"{totals[user]/counts[user]:>9.2f}")

# --- the same pipeline handles malformed input without special-casing -------
DIRTY = RAW.split("\n")[:5] + ["{not json}", ""] + RAW.split("\n")[5:10]
print("\nre-running over input containing a malformed line:")
t2, c2 = summarise(only_purchases(parse_json(read_lines(iter(DIRTY)))))
print(f"  processed {sum(c2.values())} purchases despite the bad record")

# --- itertools composes generators without materialising anything -----------
import itertools

handle = io.StringIO(RAW)
first_three = list(itertools.islice(parse_json(read_lines(handle)), 3))
print(f"\nfirst 3 records via islice (the rest never parsed):")
for r in first_three:
    print(f"  {r}")

# Chunking a stream into batches — the shape every training loop needs.
def batched(iterable, size):
    it = iter(iterable)
    while batch := list(itertools.islice(it, size)):
        yield batch


handle = io.StringIO(RAW)
sizes = [len(b) for b in batched(parse_json(read_lines(handle)), 3000)]
print(f"\nbatch sizes from a 10,000-record stream: {sizes}")
print("Constant memory throughout — no stage ever held more than one batch.")
```

## 9. Common Mistakes

**Assuming assignment copies.** It creates an alias. Use `.copy()` or
`copy.deepcopy()` when you need an independent copy.

**Mutable default arguments.** The default is created once, when the function
is defined. Use `None` and create the object inside the function.

**Shallow-copying nested structures.** The inner objects are still shared
between the copies.

**Using `not x` when you mean `x is None`.** Zero, the empty string and the
empty list are all falsy. In data work, all three are real values that mean
something.

**Using `is` to compare values.** It compares identity. Python caches small
integers and short strings, so `a is b` may be `True` for equal values
*sometimes*. That is worse than never, because the bug hides during testing.

**Reusing an iterator that is already used up.** It silently gives you
nothing. If you need two passes, build a list, or create the generator again.

**Bare `except:`.** It also catches `KeyboardInterrupt` and `SystemExit`. At
worst catch `Exception`. Catch something narrower whenever you can name it.

**Silencing exceptions with `pass`.** At the very least, log them
({{ch:py-engineering}}).

**Membership tests against a list inside a loop.** That is $O(n^2)$. Use a set.

**Changing a list while looping over it.** Python skips elements, and no error
appears. Loop over a copy, or build a new list.

**Writing loops where an array expression would do.** This is the topic of all
of {{ch:py-numpy}}.

## 10. Connection to Previous Chapters

{{ch:math-notation}} set up the notation that this book's code comments
follow. It also showed how a mathematical sum matches a Python loop.

Looking ahead within Part II: {{ch:py-functions-classes}} builds on the object
model from this chapter to cover functions, classes and modules.
{{ch:py-numpy}} answers the cost analysis in {{sec:6-mathematical-foundation}}:
it moves the same computation into compiled code. {{ch:py-pandas}} meets the
mutability question again as `SettingWithCopyWarning`. That warning is
aliasing in a different costume. {{ch:py-engineering}} covers the linters that
catch most of {{sec:9-common-mistakes}} for you.

Beyond Part II: the generator pipeline in {{sec:8-practical-example}} has the
same shape as every data-loading path from {{part:3}} onward. The batching
function at its end produces exactly what a training loop takes in
({{ch:dl-optimizers}}).

{{cite:pep8}} is the style guide that the code in this book follows.

## 11. Exercises

**Beginner**

1. Predict the output, then check it: `a = [1,2]; b = a; b += [3]; print(a)`.
   Now try it with `b = b + [3]`. Explain the difference.
2. Write a comprehension that produces the squares of the odd numbers below 20.
3. Which of these are falsy: `0`, `"0"`, `[]`, `[0]`, `{}`, `None`, `" "`?
4. Take a loop that builds a list of parsed lines. Turn it into a generator
   function.
5. What does `x is y` test? When should you use it?

**Intermediate**

6. Write a function that shows the mutable-default trap. Then fix it. Explain
   how `__defaults__` reveals the cause.
7. Build a nested structure where a shallow copy causes a bug. Show that a
   deep copy fixes it.
8. Rewrite an $O(n^2)$ deduplication as $O(n)$. Keep the original order.
9. Write a generator that yields fixed-size batches from any iterable. Make
   sure it handles a final, smaller batch correctly.
10. Explain why `for x in items: items.remove(x)` misbehaves. Give two correct
    alternatives.
11. Write a function that reads a file and returns the mean line length. It
    must use a constant amount of memory.

**Advanced**

12. Write an iterator class with `__iter__` and `__next__`, without using
    `yield`. Then rewrite it as a generator. Compare how many lines each takes.
13. Explain why `sys.getsizeof` on a generator gives the same size no matter
    how many values it will produce.
14. Time three approaches: appending to a list, filling a preallocated list,
    and a NumPy array. Use $n \in \{10^3, 10^5, 10^7\}$. Explain each
    crossover.
15. Python caches small integers. Find the cached range by experiment. Explain
    why relying on that caching is a bug.

**Implementation**

16. Build a generator pipeline. It reads a CSV, filters rows, transforms a
    column, and writes the result. It must never hold more than one row in
    memory.
17. Write `deep_equal(a, b)`, which compares nested structures by value. Write
    a test suite that shows how it differs from `==` and `is`.
18. Write an LRU cache decorator using a plain dictionary. (An LRU cache keeps
    recent results and throws out the least recently used.) Compare it with
    `functools.lru_cache` for correctness and speed.
19. Reproduce the timing table in {{sec:7-implementation}} on your own
    machine. Find the crossover point where NumPy overtakes a Python loop.

**Reasoning**

20. Python is slow, yet it dominates machine learning. Explain how both can be
    true, using {{eq:loop-cost}}.
21. Truthiness makes `if items:` read well, but it mixes up zero and "missing".
    Was that a good language design choice? Argue both sides.

## 12. Chapter Summary

Python names are labels attached to objects. Assignment moves labels and never
copies. Whether that matters depends on mutability. Rebinding a parameter only
affects the function's own name. But changing a shared object is visible to
the caller. This one rule explains aliasing, the mutable-default-argument trap,
and most of Python's surprises for programmers who come from languages with
value semantics.

Copying comes in three strengths: alias, shallow and deep. A shallow copy
shares its nested contents. That is fine for flat data and quietly wrong for
nested structures.

Truthiness treats zero, empty containers and `None` the same way. That reads
nicely, and it is a real danger in data work. There, a measured zero, an empty
result and a missing value are three different things. Test with `is None`
when you mean "missing".

Iterators produce values on demand and can be used only once. Generators are
the easy way to write them. They turn a pipeline that needs $O(n)$ memory into
one that needs $O(1)$. That is what makes datasets larger than memory
manageable.

Python is roughly 50-100× slower per operation than compiled code. Every
operation carries type checks at run time, a heap allocation and reference
counting. That cost is paid per *operation*, not per unit of data. That is
exactly why the fix is to move the loop into compiled code, not to write
cleverer Python. That is the subject of {{ch:py-numpy}}.

The container you choose changes how cost grows. Checking membership is $O(n)$
in a list and $O(1)$ in a set. Mixing them up quietly turns a linear algorithm
into a quadratic one.
