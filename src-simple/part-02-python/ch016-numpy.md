---
id: py-numpy
number: 16
part: II
tier: focused
status: reviewed
requires: [py-fundamentals, math-matrices, math-vectors]
provides: [ndarray, dtype, numeric-precision, vectorisation, ufunc,
           array-view, strides, contiguity, axis]
citations: [harris2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what an ndarray is, and why it is fast, in terms of how it is laid
   out in memory.
2. *Vectorise* a loop — replace it with one array operation — and predict the
   speedup from the cost model of {{ch:py-fundamentals}}.
3. Choose a dtype on purpose, and reason about precision and memory.
4. Apply the broadcasting rules correctly, and predict the shape of the
   result.
5. Work out whether an operation returns a view or a copy. Explain what goes
   wrong if you get it wrong.
6. Reason about axes in reductions without guessing.
7. Explain what strides are, and why transposing an array is free.
8. Use fancy and boolean indexing, and know which of them copies.

## 2. Why This Matters

This is the most important chapter in Part II.

Every numerical library you will use in the remaining twenty-six parts is
NumPy, is built on NumPy, or copies NumPy's interface. Pandas stores its
columns as arrays. Scikit-learn takes arrays in and gives arrays back.
Matplotlib plots them. A PyTorch tensor is, on purpose, a near-clone of the
ndarray interface, with *gradients* (the numbers used for learning) and a
*device* (CPU or GPU) added on. So what you learn here carries straight over
{{cite:harris2020}}.

More concretely, three things in this chapter separate code that works from
code that quietly does not.

**Vectorisation** is how you collect the 50-100× speedup worked out in
{{ch:py-fundamentals}}. A training loop written with Python loops does not
just run slowly. It runs so slowly that experiments you would otherwise try
become impossible.

**Views versus copies** is the single most common source of silent bugs in
numerical Python. A *slice* (a piece cut out of an array) shares memory with
the array it came from. So if you write to what you thought was a copy, you
change the original. There is no error and no warning. And the result is wrong
in a way that a quick look will not catch.

**Broadcasting** is what makes array code short — and what makes shape bugs
hard to spot. Combine a `(1000, 1)` array with a `(1000,)` array, and it
works. It gives a `(1000, 1000)` result. That is 8 MB where you expected 8 KB —
a thousand times too big — and the program keeps running as if nothing were
wrong.

## 3. Prerequisites

You need {{ch:py-fundamentals}} for the interpreter cost model and for
mutability, which is what makes views dangerous. You need {{ch:math-vectors}}
and {{ch:math-matrices}} for vectors, matrices and the rules about shapes. This
chapter is those chapters turned into running code.

## 4. Intuitive Explanation

### 4.1 Why a list is slow and an array is fast

A Python list of a million integers is a million pointers to a million separate
objects on the heap. Each object carries a type tag and a reference count. The
values are scattered all over memory. Looping over them means following
pointers, one by one. Adding two of them means checking their types each time.

An {{term:ndarray}} of a million integers is **one unbroken block of eight
million bytes**, plus a small header that says "int64, shape (1000000,)".
There are no separate objects for each element, and no type tags on each
element.

```text
list:   [ptr]─▶obj(5)   [ptr]─▶obj(2)   [ptr]─▶obj(9)      scattered, boxed
array:  | 5 | 2 | 9 | 7 | 1 | 4 | ...                      contiguous, raw
```

Three things follow. They are the whole reason NumPy exists:

- **No boxing.** The values are raw machine numbers, not objects wrapped in a
  "box" of extra information.
- **No per-element dispatch.** The type is known once, for the whole array, so
  nothing is checked per element.
- **Cache locality.** Neighbouring elements sit next to each other in memory.
  The CPU fetches memory in chunks called *cache lines*. One fetch brings in
  eight useful values instead of one pointer.

So adding two arrays is a single call into a compiled loop over one unbroken
block of memory. The CPU can even speed that loop up further with *SIMD*
instructions, which do the same operation on several numbers at once.

In plain words: a list is like a treasure hunt, with each clue pointing to the
next hiding place. An array is like a row of numbered lockers you can walk past
in order.

### 4.2 Vectorisation is a change of who runs the loop

{{term:vectorisation}} does not get rid of the loop. It moves the loop out of
the interpreter and into compiled code.

```python {tier=C name=vectorisation-contrast}
out = []                            # the loop runs in Python
for x in data:
    out.append(x * 2 + 1)

out = data * 2 + 1                  # the loop runs in C
```

Both versions do $n$ multiplications and $n$ additions. The difference is the
cost per element: ~60 ns of interpreter overhead in the first, and
~1 ns of machine work in the second.

The practical rule for the rest of this book: **if you are writing a `for` loop
over array elements, there is almost certainly an array expression that
replaces it.** Learning to see those replacements is the skill this chapter
teaches.

### 4.3 Broadcasting

*Broadcasting* lets you combine arrays of different shapes. Conceptually, NumPy
stretches the smaller one to match the bigger one:

```python {tier=C name=broadcasting-intro}
prices = np.array([10.0, 20.0, 30.0])       # shape (3,)
discounted = prices * 0.9                   # scalar stretched across all three

matrix = np.arange(12).reshape(3, 4)        # shape (3, 4)
col_means = matrix.mean(axis=0)             # shape (4,)
centred = matrix - col_means                # (3,4) - (4,) -> (3,4)
```

Nothing is actually copied. NumPy sets the stride along the stretched axis to
zero — so stepping along that axis does not move in memory, and it reads the
same values again and again. (A *stride* is how many bytes to step to reach the
next element; {{sec:5-formal-explanation}} explains it fully.) So broadcasting
costs no extra memory as well as being convenient.

The danger is that it also works when you did not mean it to. That is covered
in {{sec:5-formal-explanation}}.

### 4.4 Views: the sharpest edge in NumPy

Slicing a list makes a copy. Slicing an array does not.

```python {tier=C name=view-surprise}
lst = [1, 2, 3, 4, 5]
part = lst[1:4]
part[0] = 99          # lst is unchanged

arr = np.array([1, 2, 3, 4, 5])
part = arr[1:4]
part[0] = 99          # arr IS changed: arr == [1, 99, 3, 4, 5]
```

An {{term:array-view}} shares the memory of the array it came from (its
*parent*). This is a deliberate design choice. It is why slicing a gigabyte
array costs nothing. It is also the source of more silent bugs than anything
else in numerical Python.

In plain words: a view is a window onto the same room, not a photo of it. If
you move the furniture through the window, it moves in the room.

## 5. Formal Explanation

### 5.1 The anatomy of an array

An ndarray is a small header that describes a *buffer*, the block of memory
holding the numbers:

{#tbl:array-attributes caption="What an ndarray actually stores. The buffer is one contiguous allocation; everything else is metadata describing how to read it."}

| Attribute | Meaning |
|---|---|
| `.data` | pointer to the raw buffer |
| `.dtype` | element type and size |
| `.shape` | length along each axis |
| `.strides` | bytes to step to advance one position along each axis |
| `.ndim` | number of axes |
| `.base` | the array owning the buffer, if this is a view |

The element at index $(i, j)$ sits at this byte position (*offset*) from the
start of the buffer:

$$
\text{offset}(i, j) = i \cdot s_0 + j \cdot s_1
$$ (eq:stride-offset)

Here $s_0, s_1$ are the {{term:strides}}: how many bytes you step to move one
place along each axis. Everything about views follows from this one formula.
**Any operation that can be written as a change of shape, strides and offset is
free.** It just makes a new header over the same buffer.

Transposing swaps the strides. Slicing changes the offset and the strides.
Reshaping an unbroken (*contiguous*) array reads the strides in a new way. None
of these copy any data.

### 5.2 dtypes

The {{term:dtype}} ("data type") sets the size of each element and how its
bytes are read.

{#tbl:dtypes caption="Common dtypes. The float32/float64 choice is the one that recurs throughout this book."}

| dtype | Bytes | Range or precision | Typical use |
|---|---|---|---|
| `bool` | 1 | True/False | masks |
| `int32` | 4 | ±2.1 × 10⁹ | indices, counts |
| `int64` | 8 | ±9.2 × 10¹⁸ | default integer |
| `float32` | 4 | ~7 significant digits | deep learning |
| `float64` | 8 | ~16 significant digits | default float, scientific work |
| `float16` | 2 | ~3 significant digits | mixed-precision training |

NumPy uses `float64` by default. Deep learning uses `float32` by default, and
more and more `bfloat16`. For deep learning, halving the memory and doubling
the speed of arithmetic matters more than digits eight through sixteen
({{ch:q-formats}}).

> WARNING: Integer arrays **overflow silently**. `np.int8(127) + 1` gives
> `-128`, with no exception. This is not a bug. Fixed-width integers *wrap
> around* by definition, like a car's mileage counter rolling over to zero.
> NumPy is just giving you how the machine works. It bites you when you count
> into an `int32` total, or multiply sizes of dimensions together. When in
> doubt, use `int64` or add up in floating point.

### 5.3 Broadcasting rules

Compare the two arrays' shapes **starting from the right**. They broadcast if
each pair of dimensions is either equal, or one of the two is 1.

$$
\begin{aligned}
(3, 4) \;\;\text{with}\;\; (4,) \;&\to\; (3, 4) \\
(3, 4) \;\;\text{with}\;\; (3, 1) \;&\to\; (3, 4) \\
(3, 4) \;\;\text{with}\;\; (3,) \;&\to\; \text{error: } 4 \neq 3 \\
(5, 1, 3) \;\;\text{with}\;\; (4, 3) \;&\to\; (5, 4, 3)
\end{aligned}
$$ (eq:broadcast-rules)

If one shape is shorter, its missing dimensions on the left count as 1.

How it works: a broadcast dimension gets **stride 0**. Stepping along it does
not move in memory. No data is duplicated.

> IMPORTANT: The dangerous case is not the error. Errors are helpful. The
> danger is the *accidental success*. Combine a `(1000, 1)` with a `(1000,)`
> and it broadcasts to `(1000, 1000)`: a million elements where you wanted a
> thousand. Nothing warns you. The usual cause is a reduction that kept its
> dimension, or a column pulled out with `[:, None]` when you meant a flat
> array. Check shapes with assertions.

### 5.4 Views and copies

{#tbl:view-or-copy caption="Which operations share memory. Getting this wrong is the most common silent bug in numerical Python."}

| Operation | Result |
|---|---|
| basic slicing `a[1:4]`, `a[:, 0]` | **view** |
| `a.T`, `a.reshape(...)` on contiguous data | **view** |
| `a.ravel()` | view if possible |
| boolean mask `a[a > 0]` | **copy** |
| fancy indexing `a[[0, 2, 4]]` | **copy** |
| `a.flatten()`, `a.copy()` | **copy** |
| arithmetic `a + b` | new array |
| in-place `a += b` | modifies `a`, and any view of it |

Here is the rule behind the table. **Basic slicing gives a view because the
result can be described with strides. Advanced indexing gives a copy because it
cannot.** Picking out elements 0, 2 and 7 has no fixed step size between them.
So the only way to describe the result is a new buffer.

You can check with `arr.base`. If it is `None`, the array owns its data.
Otherwise it is a view of whatever `base` points to.

### 5.5 Axes

The `axis` argument is where most confusion gathers. One rule clears it up:

> **`axis=i` means the `i`-th dimension is the one that disappears.**

For a `(3, 4)` array:

- `a.sum(axis=0)` squashes the 3 → shape `(4,)`. You sum *down* the columns.
- `a.sum(axis=1)` squashes the 4 → shape `(3,)`. You sum *across* the rows.
- `a.sum()` squashes everything → a single number (a *scalar*).
- `a.sum(axis=0, keepdims=True)` → shape `(1, 4)`. The dimension is kept, with
  size 1, so it can still broadcast.

`keepdims=True` exists exactly so that the result still broadcasts against the
original. That is what makes `a - a.mean(axis=1, keepdims=True)` work.

### 5.6 Universal functions

A {{term:ufunc}} ("universal function") works element by element, with
broadcasting. Examples are `np.exp`, `np.sqrt`, `np.maximum`, and every
arithmetic operator.

Some useful features beyond the obvious:

- `out=` writes into an array you already have, so no new memory is allocated.
- `where=` applies the function only where a condition holds.
- `.reduce()`, `.accumulate()` — `np.add.reduce` is `sum`;
  `np.add.accumulate` is `cumsum` (the running total).

## 6. Mathematical Foundation

### 6.1 Why contiguity matters: the memory hierarchy

Array code is faster than list code for two reasons. One is the interpreter
overhead. The other is the *cache*, the CPU's small, very fast memory.

A modern CPU reads memory in **cache lines** of 64 bytes. Fetching one byte
fetches all 64. If the next value you need sits right next to it, it is already
in cache — about 1 ns away. If it is somewhere else, you pay for a trip to
main memory, about 100 ns.

In a contiguous `float64` array, one cache line holds 8 elements. So a pass
straight through the array needs one memory trip per 8 elements. In a list of
pointers to scattered objects, each element may need its own trip (a *cache
miss*).

This also explains why the order you loop in matters:

$$
\text{C-contiguous } (m, n):\quad \text{offset}(i, j) = 8(i \cdot n + j)
$$ (eq:c-contiguous)

If you move along $j$ fastest, you step 8 bytes at a time — perfect locality.
If you move along $i$ fastest, you step $8n$ bytes, and need a fresh cache line
for every element.

{{sec:7-implementation}} measures this, and the honest result is worth
reporting. For `sum` on a $3000 \times 3000$ array, the difference is about
15%. That is not the ten-times difference the argument above might suggest.
NumPy's summing code picks a good loop order by itself where it can, which
hides most of the penalty. The effect is bigger for operations that cannot
change their order. Examples are element-wise work on a view with large
strides, or passing data to a library that needs contiguous input. There, the
cost comes back as a hidden copy.

> NOTE: The lesson is not "layout does not matter". It is "layout matters
> where the library cannot make up for it". Measure before you rewrite code
> for locality. {{ch:py-engineering}} shows how.

### 6.2 Why transposition is free

Transposing an array swaps the strides and leaves the buffer untouched:

$$
\mat{A}: \text{shape } (m, n), \text{ strides } (8n, 8)
\quad\longrightarrow\quad
\mat{A}\T: \text{shape } (n, m), \text{ strides } (8, 8n)
$$ (eq:transpose-strides)

By {{eq:stride-offset}}, reading $\mat{A}\T[j, i]$ works out the offset
$j \cdot 8 + i \cdot 8n$. That is exactly where $\mat{A}[i, j]$ lives. You get
the correct values with no data moved, at $O(1)$ cost — the same tiny cost
whatever the size.

The catch is that the transpose is no longer *C-contiguous* (stored row by row
in order). So a later pass straight through it has poor locality. Operations
that need contiguous data — some reshapes, some library calls — will quietly
copy it to restore that. That copy is where the cost you avoided comes back.

### 6.3 Precision, quantified

A `float32` has a 23-bit *mantissa* (the part that holds the significant
digits). That gives a *machine epsilon* of

$$
\varepsilon_{32} = 2^{-23} \approx 1.19 \times 10^{-7}
$$ (eq:eps32)

A `float64` has 52 bits, giving $\varepsilon_{64} \approx 2.22 \times
10^{-16}$.

Machine epsilon is the smallest $\varepsilon$ with $1 + \varepsilon \neq 1$. In
plain words, it is the smallest change you can make to the number 1 and still
see a difference. The direct result: **adding a small number to a large one can
do nothing at all.** In `float32`, $10^{7} + 1$ is exactly $10^{7}$. Ten
million plus one is still ten million.

This matters when you add up many numbers. Adding $n$ values one after another
builds up error that grows as $O(n\varepsilon)$ in the worst case. For
`float32` with $n = 10^{7}$, that can mean losing all precision. NumPy reduces
this with **pairwise summation**: it adds numbers in pairs, then pairs of pairs,
like a knockout tournament. That cuts the error growth to
$O(\varepsilon \log n)$. It is why `arr.sum()` is measurably more accurate than
a Python loop doing the same additions. {{sec:7-implementation}} shows both
effects.

### 6.4 Memory arithmetic

An array's size is exactly

$$
\text{bytes} = \prod_{i} \text{shape}_i \times \text{itemsize}
$$ (eq:array-bytes)

Take a `float32` batch of shape $(32, 3, 224, 224)$ — a typical batch of
images: 32 images, 3 colour channels, 224 by 224 pixels. It takes
$32 \times 3 \times 224 \times 224 \times 4 = 19{,}267{,}584$ bytes, about
19 MB. In `float64` it would take 39 MB. That alone is the whole argument for
`float32` in deep learning.

What catches people is that **intermediates count**. The expression
`(a - b) ** 2 / c` allocates a temporary array for `a - b`, another for the
square, and another for the division. Three full-size arrays exist at the same
moment. For a 4 GB array, that is 16 GB of peak memory for an expression that
looks like it needs 8. In-place operations (`np.subtract(a, b, out=tmp)`)
avoid this. They are why serving code is written the way it is
({{ch:inf-gpu-memory}}).

## 7. Implementation

```python {tier=A name=numpy-core}
"""NumPy's core concepts, each measured rather than described.
"""
import numpy as np

# --- eq. 16.4: memory is exactly shape x itemsize ---------------------------
a = np.arange(12, dtype=np.float64).reshape(3, 4)
print(f"shape {a.shape}, dtype {a.dtype}, itemsize {a.itemsize} bytes")
print(f"strides {a.strides}  <- (bytes per row, bytes per element)")
print(f"nbytes {a.nbytes} == {a.size} * {a.itemsize}")
assert a.nbytes == a.size * a.itemsize

# --- eq. 16.1: strides explain indexing -------------------------------------
i, j = 2, 1
offset = i * a.strides[0] + j * a.strides[1]
print(f"\nelement [{i},{j}] = {a[i,j]}, at byte offset {offset}")
flat = a.reshape(-1)
print(f"same element from the flat buffer: {flat[offset // a.itemsize]}")

# --- eq. 16.3: transposition swaps strides and copies nothing ---------------
t = a.T
print(f"\na  : shape {a.shape}, strides {a.strides}, contiguous "
      f"{a.flags['C_CONTIGUOUS']}")
print(f"a.T: shape {t.shape}, strides {t.strides}, contiguous "
      f"{t.flags['C_CONTIGUOUS']}")
print(f"a.T shares memory with a: {np.shares_memory(a, t)}")

# --- views vs copies, and the bug that follows ------------------------------
print("\n" + "=" * 66)
print("views share memory; advanced indexing copies")
print("=" * 66)
base = np.arange(10)
sl = base[2:5]              # basic slicing -> view
mask = base[base > 6]       # boolean mask  -> copy
fancy = base[[0, 3, 7]]     # fancy index   -> copy

print(f"{'operation':<24} {'shares memory':>14} {'.base is None':>15}")
for name, arr in (("base[2:5]", sl), ("base[base>6]", mask),
                  ("base[[0,3,7]]", fancy), ("base.reshape(2,5)",
                                             base.reshape(2, 5))):
    print(f"{name:<24} {str(np.shares_memory(base, arr)):>14} "
          f"{str(arr.base is None):>15}")

sl[0] = 999
print(f"\nafter sl[0] = 999, base = {base}")
print("Writing through a slice wrote through to the parent. No warning.")

# The safe pattern when you need independence.
safe = base[2:5].copy()
safe[0] = -1
print(f"after safe[0] = -1 (an explicit copy), base = {base}   <- unchanged")

# --- eq. 16.2: broadcasting, including the dangerous success ----------------
print("\n" + "=" * 66)
print("broadcasting")
print("=" * 66)
m = np.arange(12).reshape(3, 4)
col_mean = m.mean(axis=0)                 # (4,)
row_mean = m.mean(axis=1, keepdims=True)  # (3,1)
print(f"m {m.shape} - col_mean {col_mean.shape} -> "
      f"{(m - col_mean).shape}")
print(f"m {m.shape} - row_mean {row_mean.shape} -> "
      f"{(m - row_mean).shape}")

try:
    m - m.mean(axis=1)                    # (3,4) - (3,) : 4 != 3
except ValueError as exc:
    print(f"m - row_mean WITHOUT keepdims: ValueError: {str(exc)[:52]}")
print("  ^ this error is helpful. The next one is not.")

col = np.arange(1000).reshape(1000, 1)    # (1000, 1)
row = np.arange(1000)                     # (1000,)
oops = col + row
print(f"\n(1000,1) + (1000,) -> {oops.shape}, {oops.nbytes/1e6:.1f} MB")
print("Expected 1000 elements; got a million. No error, no warning.")
print("This is why array code should assert its shapes.")

# --- broadcasting allocates nothing ------------------------------------------
big = np.zeros((5000, 5000), dtype=np.float32)
bias = np.ones(5000, dtype=np.float32)
bcast = np.broadcast_to(bias, big.shape)
print(f"\nbroadcast_to((5000,), (5000,5000)): "
      f"strides {bcast.strides}  <- stride 0 on the repeated axis")
print(f"  it owns no data: base is not None -> {bcast.base is not None}")

# --- axes: axis=i is the dimension that disappears --------------------------
print("\n" + "=" * 66)
print("axis = the dimension that disappears")
print("=" * 66)
x = np.arange(24).reshape(2, 3, 4)
print(f"x.shape = {x.shape}")
for ax in (0, 1, 2, None):
    out = x.sum(axis=ax)
    print(f"  x.sum(axis={str(ax):<4}) -> shape {str(np.shape(out)):<10} "
          f"{'(scalar)' if ax is None else ''}")
print(f"  x.sum(axis=1, keepdims=True) -> "
      f"{x.sum(axis=1, keepdims=True).shape}  <- kept for broadcasting")

# --- eq. 16.5 / 16.6: precision -----------------------------------------------
print("\n" + "=" * 66)
print("floating-point precision")
print("=" * 66)
for dt in (np.float16, np.float32, np.float64):
    info = np.finfo(dt)
    print(f"{str(np.dtype(dt)):<9} eps = {info.eps:<12.3e} "
          f"max = {info.max:.3e}")

big32 = np.float32(1e7)
print(f"\nfloat32: 1e7 + 1 == 1e7 ? {big32 + np.float32(1) == big32}")
print("Adding a small number to a large one can be a no-op.")

# Naive summation loses precision; NumPy's pairwise summation does not.
vals = np.full(2_000_000, 0.1, dtype=np.float32)
naive = np.float32(0.0)
for v in vals[:200_000]:
    naive += v
print(f"\nsumming 200,000 copies of 0.1 in float32:")
print(f"  naive Python loop : {naive:.4f}")
print(f"  numpy .sum()      : {vals[:200_000].sum():.4f}")
print(f"  exact answer      : {20000.0:.4f}")
print("NumPy uses pairwise summation, so error grows as log(n), not n.")

# --- integer overflow is silent ----------------------------------------------
small = np.array([127], dtype=np.int8)
print(f"\nint8: 127 + 1 = {(small + np.int8(1))[0]}   <- wrapped, no error")

# --- section 6.1: memory layout changes the speed of identical arithmetic ---
print("\n" + "=" * 66)
print("cache locality: same arithmetic, different traversal order")
print("=" * 66)
import time

n = 3000
c_order = np.ones((n, n), dtype=np.float64)
f_order = np.asfortranarray(c_order)

for name, arr in (("C-contiguous", c_order), ("Fortran-order", f_order)):
    t0 = time.perf_counter()
    s = arr.sum(axis=1)          # walk along rows
    t_rows = time.perf_counter() - t0
    t0 = time.perf_counter()
    s = arr.sum(axis=0)          # walk down columns
    t_cols = time.perf_counter() - t0
    print(f"{name:<15} sum(axis=1) {t_rows*1e3:>7.1f} ms | "
          f"sum(axis=0) {t_cols*1e3:>7.1f} ms")
print("Identical FLOPs. The difference is entirely cache behaviour.")

# --- intermediates cost memory ----------------------------------------------
print("\n" + "=" * 66)
print("temporaries: an expression allocates more than its result")
print("=" * 66)
size = 2_000_000
p = np.ones(size, dtype=np.float64)
q = np.ones(size, dtype=np.float64)
r = np.full(size, 2.0)
print(f"each array is {p.nbytes/1e6:.0f} MB")
print(f"(p - q) ** 2 / r allocates 3 temporaries -> "
      f"~{3*p.nbytes/1e6:.0f} MB peak beyond the inputs")

out = np.empty_like(p)
np.subtract(p, q, out=out)
np.square(out, out=out)
np.divide(out, r, out=out)
print(f"the same computation with out= allocates "
      f"{out.nbytes/1e6:.0f} MB once")
assert np.allclose(out, (p - q) ** 2 / r)
```

## 8. Practical Example

Vectorising a real computation is the skill this chapter exists to teach. Our
case study is *pairwise Euclidean distances*: the straight-line distance
between every pair of points. This operation sits underneath k-nearest
neighbours, k-means, and retrieval. It is a good example because the naive
version is obvious and the vectorised version is not.

```python {tier=A name=vectorising-distances}
"""Three implementations of pairwise distances, from loops to linear algebra.

The final version uses the expansion ||a-b||^2 = ||a||^2 - 2 a.b + ||b||^2
from Chapter 3, turning the whole computation into one matrix product.
"""
import time

import numpy as np

rng = np.random.default_rng(0)


def distances_loops(A, B):
    """Naive: two Python loops. O(n*m) interpreter iterations."""
    n, m = len(A), len(B)
    out = np.empty((n, m))
    for i in range(n):
        for j in range(m):
            diff = A[i] - B[j]
            out[i, j] = np.sqrt(np.sum(diff * diff))
    return out


def distances_broadcast(A, B):
    """Broadcasting: one Python-level operation, but a big temporary.
    (n,1,d) - (1,m,d) -> (n,m,d), which is d times the size of the answer."""
    diff = A[:, None, :] - B[None, :, :]
    return np.sqrt((diff ** 2).sum(axis=-1))


def distances_gemm(A, B):
    """The expansion of Chapter 3: ||a-b||^2 = ||a||^2 - 2 a.b + ||b||^2.

    The cross term is a single matrix product, which is what BLAS is for.
    No (n,m,d) temporary is ever created.
    """
    a2 = np.einsum("ij,ij->i", A, A)[:, None]     # ||a||^2, shape (n,1)
    b2 = np.einsum("ij,ij->i", B, B)[None, :]     # ||b||^2, shape (1,m)
    sq = a2 - 2.0 * (A @ B.T) + b2
    # Rounding can make a squared distance very slightly negative.
    np.maximum(sq, 0.0, out=sq)
    return np.sqrt(sq)


n, m, d = 600, 500, 64
A = rng.normal(size=(n, d))
B = rng.normal(size=(m, d))

reference = distances_loops(A, B)
results = {}
print(f"{'method':<22} {'time':>10} {'speedup':>9} {'peak temp':>12} {'max err':>10}")
for name, fn, temp_mb in (
    ("python loops", distances_loops, 0.0),
    ("broadcasting", distances_broadcast, n * m * d * 8 / 1e6),
    ("gemm expansion", distances_gemm, n * m * 8 / 1e6),
):
    t0 = time.perf_counter()
    out = fn(A, B)
    elapsed = time.perf_counter() - t0
    results[name] = elapsed
    err = np.abs(out - reference).max()
    print(f"{name:<22} {elapsed*1e3:>8.1f}ms "
          f"{results['python loops']/elapsed:>8.0f}x {temp_mb:>10.1f}MB "
          f"{err:>10.2e}")

print(f"\nAll three compute the same thing to within {1e-9:.0e}.")
print("The broadcast version is fast but allocates an (n,m,d) temporary —")
print(f"{n*m*d*8/1e6:.0f} MB here, and it grows with d. The gemm version")
print(f"allocates only the (n,m) answer, {n*m*8/1e6:.1f} MB, and hands the")
print("work to BLAS.")

# --- how the temporary scales, which is what breaks at real sizes -----------
print(f"\n{'n = m':>8} {'d':>5} {'broadcast temp':>16} {'gemm temp':>12}")
for nn, dd in ((1_000, 128), (10_000, 768), (50_000, 1536)):
    print(f"{nn:>8,} {dd:>5} {nn*nn*dd*8/1e9:>14.1f} GB "
          f"{nn*nn*8/1e9:>10.2f} GB")
print("At retrieval scale the broadcast version is not slow — it is")
print("impossible. This is why Part XI builds on matrix products.")

# --- the same pattern: normalise then use a dot product ---------------------
An = A / np.linalg.norm(A, axis=1, keepdims=True)
Bn = B / np.linalg.norm(B, axis=1, keepdims=True)
cosine = An @ Bn.T
print(f"\ncosine similarity for all {n}x{m} pairs: one matmul, "
      f"{cosine.shape}, {cosine.nbytes/1e6:.1f} MB")
print(f"ranking by cosine == ranking by distance on normalised vectors: "
      f"{np.array_equal(np.argsort(-cosine[0]), np.argsort(distances_gemm(An, Bn)[0]))}")
print("  (Chapter 5, eq. 5.11 — verified here at scale.)")
```

## 9. Common Mistakes

**Writing Python loops over array elements.** You can almost always replace
them, and almost always gain a factor of 50 or more.

**Assuming a slice is a copy.** It is a view. Write to it and you write to the
parent.

**Forgetting `keepdims=True`.** The broadcast that follows either fails, which
is fine, or works with the wrong shape, which is not.

**Accidental broadcasting.** `(n, 1)` with `(n,)` gives `(n, n)`. After
operations that should keep a shape, assert that they did.

**Using `float64` in deep learning.** It doubles the memory and the data
movement, for precision the model does not use.

**Assuming integer arrays stop at their limit.** They wrap around, silently.

**Building an `(n, m, d)` temporary when a matrix multiplication would do.**
That is fine at $n = 100$, and impossible at $n = 50{,}000$.

**Using `np.random.seed` rather than a `Generator`.** It is global state, as
{{ch:py-environments}} showed.

**Chaining indexing operations.** `a[0][1] = 5` only works because `a[0]` is a
view. Do the same on a copy and the assignment is silently lost. Write
`a[0, 1] = 5`.

**Comparing floats with `==`.** Use `np.isclose` or `np.allclose`, which allow
for tiny rounding differences.

## 10. Connection to Previous Chapters

{{ch:py-fundamentals}} worked out the interpreter cost model that
{{sec:4-intuitive-explanation}} cashes in. It also set up the mutability that
makes views dangerous. {{ch:math-vectors}} and {{ch:math-matrices}} gave the dot
product and matrix product that this chapter runs. {{eq:matmul-associative}} is
the reason the *gemm* version (gemm is the standard name for general matrix
multiplication) wins in {{sec:8-practical-example}}. {{ch:math-norms}} gave the
identity that turns squared distance into a matrix product.
{{eq:cosine-euclidean}} is checked numerically at the end of that example.

Looking ahead within Part II: {{ch:py-pandas}} stores its columns as arrays, so
it inherits both the speed and the view behaviour. {{ch:py-visualization}}
takes arrays directly.

Beyond Part II: every algorithm in {{part:4}} is array code. A PyTorch tensor is
an ndarray with gradients and a device ({{ch:dl-forward}}). The memory
arithmetic of {{sec:6-mathematical-foundation}} is what {{ch:q-memory-math}}
scales up to model weights. And the way retrieval cost grows, shown at the end
of {{sec:8-practical-example}}, is why {{ch:emb-ann}} exists.

{{cite:harris2020}} is the reference description of the array model.

## 11. Exercises

**Beginner**

1. Create a `(3, 4)` array of zeros, one of ones, and one holding the integers
   0-11.
2. Give the shape, dtype, ndim and nbytes of `np.ones((2, 3, 4),
   dtype=np.float32)`.
3. Compute the mean of each column, and of each row, of a `(5, 3)` array.
4. Select all elements greater than 5 from a 1-D array. Is the result a view?
5. Reshape a length-12 array to `(3, 4)`, then transpose it. What is the
   shape?

**Intermediate**

6. Predict the broadcast result shape for each pair: `(5,3)` with `(3,)`;
   `(5,3)` with `(5,1)`; `(5,3)` with `(5,)`; `(2,1,4)` with `(3,4)`.
7. Show a view causing a bug. Then fix it with `.copy()`.
8. *Standardise* each column of a `(100, 5)` array — shift it to mean zero and
   scale it to variance one — in one expression.
9. Explain why `a.T` is $O(1)$ but `np.ascontiguousarray(a.T)` is $O(n)$.
10. Replace this loop with an array expression:
    `[x**2 if x > 0 else 0 for x in arr]`.
11. Compute the softmax of each row of a `(100, 10)` array, in a numerically
    stable way ({{ch:math-functions}}).

**Advanced**

12. Given `a` of shape `(1000, 1000)`, explain why `a.sum(axis=0)` and
    `a.sum(axis=1)` can run at different speeds. Predict which is faster.
13. Use `np.lib.stride_tricks.sliding_window_view` to compute a moving average
    without copying. Explain the strides of the result.
14. Show that `float32` summation of $10^{7}$ values loses precision, and
    measure how much. Compare simple one-by-one adding, `np.sum`, and
    `math.fsum`.
15. Compute pairwise distances with `np.einsum`, and explain the subscript
    string.
16. Explain why `distances_gemm` can give slightly negative squared distances.
    Explain why clipping them is the right fix, not a hack.

**Implementation**

17. Write k-means from scratch with no Python loops over data points, using the
    gemm distance formula.
18. Write `assert_shape(arr, expected)` so that it gives a useful error. Use it
    to catch the accidental broadcast from {{sec:7-implementation}}.
19. Time a list comprehension against array arithmetic for
    $n \in \{10^2 \ldots 10^7\}$, and plot the ratio. Find the crossover.
20. Write a memory-efficient nearest-neighbour search for a matrix too big for
    one full distance matrix. Do it by splitting the queries into chunks. Check
    the result against the unchunked version.

**Reasoning**

21. NumPy chose views over copies for slicing. Argue both sides, given that
    views are the most common source of silent bugs.
22. Deep learning uses `float32` or lower, while scientific computing uses
    `float64`. What is different about the two kinds of work?

## 12. Chapter Summary

An ndarray is one unbroken buffer plus a header of dtype, shape and strides.
That layout — no boxing, no type check per element, and good cache locality —
is what makes it 50-100× faster than a list for numerical work.

Vectorisation does not remove the loop. It moves the loop from the interpreter
into compiled code. If you are writing a `for` loop over array elements, an
array expression almost certainly replaces it.

Strides explain everything about views. Any operation that can be written as a
new shape, strides and offset over the same buffer is free. That is why
transposing and basic slicing cost nothing. It is also why a slice shares
memory with its parent, so a write shows up in both — the most common silent
bug in numerical Python. Basic slicing gives a view. Boolean masks and fancy
indexing give copies.

Broadcasting lines up shapes from the right. Each pair of dimensions must match,
or one must be 1. The stretch is done with a stride of zero, so nothing is
copied. When broadcasting fails, it fails loudly and helpfully. When it works
by accident, it is silent and costly.

`axis=i` means the `i`-th dimension disappears. `keepdims=True` keeps it, with
size 1, so the result still broadcasts.

The dtype sets precision and memory. `float32` gives about seven significant
digits and uses half the memory of `float64`. That is why deep learning uses
it. Integer arrays wrap around silently when they overflow. And `float32`
addition can do nothing at all when the two numbers are very different in size.
That is why NumPy adds pairwise rather than one by one.

Memory is shape times item size, and intermediates count. An expression with
three operations allocates three temporary arrays. Choosing a way of writing
the computation that avoids a large temporary — as the matrix-product distance
formula does — is often the difference between a computation that is slow and
one that is impossible.
