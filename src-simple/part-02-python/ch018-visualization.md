---
id: py-visualization
number: 18
part: II
tier: focused
status: reviewed
requires: [py-pandas]
provides: [figure-axes]
citations: [hunter2007]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell the figure apart from the axes. Use the object-oriented interface
   instead of the global `pyplot` state.
2. Explain why the state-machine interface breaks down in code that runs as a
   program.
3. Choose a chart type from the shape of the question, not out of habit.
4. Build figures with several panels that share the same scales.
5. Produce figures that render correctly with no screen attached, and inside a
   document.
6. Recognise the standard ways a chart misleads. These include cut-off axes and
   summary numbers that hide what the data really looks like.
7. Plot the diagnostic charts that come up again and again in this book:
   learning curves, residuals, distributions, and confusion matrices.

## 2. Why This Matters

In this book, a chart is a tool for finding problems, not a way to dress up a
presentation. Its job is to show you things about your data and your models
that numbers alone do not.

The classic demonstration is *Anscombe's quartet*, and it deserves its fame. It
is four datasets with the same means, the same variances, the same
correlations and the same regression lines. Yet they look nothing alike.
Summary statistics throw information away. A single plot shows you in one
second what a table of averages and spreads hides completely.
{{sec:6-mathematical-foundation}} builds it.

In plain words: two datasets can have identical numbers in the summary and
still be completely different underneath.

The plots you will rely on later are diagnostic ones. Each answers a question.

- A *learning curve* shows the model's error as training goes on. It tells
  overfitting apart from underfitting ({{ch:ml-metrics}}).
- A *residual plot* shows the errors left over after fitting. It reveals when a
  linear model has missed a curve in the data ({{ch:ml-linear-regression}}).
- A *distribution plot* shows how values are spread. It exposes the skew that
  will break your assumption that data is normally distributed
  ({{ch:math-inference}}).
- An *attention heatmap* shows which of two very different failure modes a
  retrieval system is in ({{ch:tf-scaled-dot-product}}).

None of these are decoration. Each one answers a question that you cannot
answer from a single number.

Matplotlib is the foundation underneath {{cite:hunter2007}}. It is not the
friendliest library. But almost every other Python plotting tool either builds
on it or defines itself in reaction to it. So learning how its objects fit
together is the skill that carries over to everything else.

## 3. Prerequisites

You need {{ch:py-pandas}} for DataFrames and {{ch:py-numpy}} for arrays.
Matplotlib takes both directly as input.

## 4. Intuitive Explanation

### 4.1 Figure and axes

Two objects carry almost all of Matplotlib's structure.

A **Figure** is the whole canvas — think of it as the page. An **Axes** is one
plot on that page. It has its own coordinate system, tick marks, labels and
data. A figure can hold one axes or many.

```text
┌─ Figure ───────────────────────────────┐
│  ┌─ Axes ──────┐   ┌─ Axes ──────┐     │
│  │  a plot     │   │  another    │     │
│  │  x/y scales │   │  plot       │     │
│  └─────────────┘   └─────────────┘     │
│  suptitle, shared legend, layout       │
└────────────────────────────────────────┘
```

Confusingly, "axes" is singular here. One `Axes` object is one plot, not one
axis line. The individual x and y axis lines are `ax.xaxis` and `ax.yaxis`.

Almost everything you want to do is a method on an `Axes`: `ax.plot`,
`ax.scatter`, `ax.set_xlabel`, `ax.legend`.

### 4.2 Two interfaces, and why one of them is a trap

Matplotlib has two interfaces. One is a **state-machine** interface, copied from
the older tool MATLAB. The other is **object-oriented**.

```python {tier=C name=two-interfaces}
# state machine: operates on "the current figure", whatever that is
plt.plot(x, y)
plt.xlabel("time")
plt.title("results")

# object-oriented: explicit about what you are modifying
fig, ax = plt.subplots()
ax.plot(x, y)
ax.set_xlabel("time")
ax.set_title("results")
```

The first is shorter. It is fine for a quick throwaway line in a notebook. But
it fails as soon as your code becomes a real program. The reason is that "the
current figure" is global, changeable state — one shared thing that any code
can alter. A function that draws into the current figure cannot safely be
called twice. You cannot combine it with other functions. And it interacts
unpredictably with any other code that plots.

In plain words: the state-machine style is like several people writing on one
shared whiteboard without saying whose turn it is.

> IMPORTANT: Use `fig, ax = plt.subplots()` and call methods on `ax`. This book
> does that everywhere. A function that takes an `ax` parameter and draws into
> it can be reused and tested. A function that calls `plt.plot` can be neither.

### 4.3 Choosing a chart

The chart type follows from the question you are asking. And there are not many
questions.

{#tbl:chart-choice caption="Chart selection by question. Most of what goes wrong is choosing by habit rather than by question."}

| Question | Chart |
|---|---|
| How does one variable change over time or order? | line |
| How are two continuous variables related? | scatter |
| What is the distribution of one variable? | histogram, KDE |
| How do distributions compare across groups? | box, violin, strip |
| How do quantities compare across categories? | bar |
| How do two categorical dimensions interact? | heatmap |
| How much of a total does each part contribute? | stacked bar — not a pie |

(A KDE, or *kernel density estimate*, is a smooth curve version of a
histogram.)

Two rules are worth learning by heart.

- **Bar charts must start at zero.** The bar's length shows the value. If you
  cut the bottom off, the lengths no longer match the values, and the chart
  lies in proportion.
- **Line charts do not need to.** A line's *slope* shows the change. Zero is
  often irrelevant to that.

## 5. Formal Explanation

### 5.1 The object hierarchy

Everything that gets drawn is an **Artist**. The hierarchy looks like this:

```text
Figure
├── Axes
│   ├── XAxis / YAxis  → ticks, labels, gridlines
│   ├── Line2D, PathCollection, Rectangle, ...   (the data)
│   ├── Legend
│   └── Text (title, annotations)
└── Text (suptitle)
```

Plotting methods return the artists they create. That is how you change them
later:

```python {tier=C name=artists}
line, = ax.plot(x, y)          # note the comma: plot returns a list
line.set_color("crimson")
line.set_linewidth(2)
```

### 5.2 Creating figures

```python {tier=C name=creating-figures}
fig, ax = plt.subplots(figsize=(6, 4), dpi=120)           # one panel
fig, axes = plt.subplots(2, 3, figsize=(12, 6),           # a grid
                         sharex=True, sharey=True)
fig, axes = plt.subplot_mosaic([["big", "top"],           # uneven layout
                                ["big", "bottom"]])
```

`sharex`/`sharey` matter more than they look. Panels drawn on different scales
invite false comparisons. When the panels share a scale, comparing them is
honest.

`fig.tight_layout()` or `layout="constrained"` stops labels from overlapping.

### 5.3 Backends and headless rendering

A **backend** is the engine Matplotlib draws through. Interactive backends open
a window on screen. File backends write to disk.

```python {tier=C name=backend}
import matplotlib
matplotlib.use("Agg")      # must precede pyplot import
import matplotlib.pyplot as plt
```

`Agg` is the non-interactive backend that produces raster images (grids of
pixels). It is what you need on a server, in CI (continuous integration — the
automatic test runs on each code change), or in any script that runs with no
display. That is called running *headless*. It includes every Tier A listing in
this book.

> PRODUCTION TIP: In any script that runs for a long time, close figures
> yourself with `plt.close(fig)`. Matplotlib keeps a reference to every figure
> made through `pyplot`. So a loop that creates a thousand figures keeps all
> thousand in memory. In a training loop that saves one plot per epoch (one
> pass over the training data), this is a real memory leak, and a common one.

Save with `fig.savefig(path, dpi=150, bbox_inches="tight")`. Use PNG for raster
output. Use SVG or PDF for anything that will be printed or zoomed, because
those formats stay sharp at any size.

### 5.4 Scales and axis limits

```python {tier=C name=scales}
ax.set_yscale("log")           # for data spanning orders of magnitude
ax.set_xlim(0, 100)
ax.set_ylim(bottom=0)          # bars must start at zero
```

Log scales are the right default whenever the data spans orders of magnitude —
that is, many powers of ten. Examples are learning rates, loss curves, latency
(delay) distributions and model sizes. Here is why. Say a loss falls from 4.0
to 0.4, and then from 0.4 to 0.04. On a linear axis, the first looks like one
big improvement and the second looks like nothing. But both are tenfold drops.
On a log axis they look like equal drops, which is the honest picture
({{ch:math-functions}}).

### 5.5 Direct labelling and small multiples

Two techniques do more for readability than any amount of styling.

**Direct labelling.** A legend makes the reader look away from the data, match
a colour, and look back. They must do that for every series, every time.
Writing each line's name at its right-hand end removes that round trip
completely:

```python {tier=C name=direct-labelling}
for name, series in results.items():
    ax.plot(x, series)
    ax.annotate(name, (x[-1], series[-1]),
                xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9)
```

This also survives printing in greyscale and colour blindness, because you no
longer need colour to tell which line is which
({{sec:5-formal-explanation}} below). Use a legend only when the lines overlap
so heavily that the labels would collide. Otherwise, label directly.

**Small multiples.** When you compare many groups, draw one panel per group on
*shared axes*. That beats one crowded panel with many overlapping lines. The
eye is good at comparing positions across panels. It is bad at untangling
lines that cross each other.

```python {tier=C name=small-multiples}
fig, axes = plt.subplots(2, 4, figsize=(14, 6), sharex=True, sharey=True)
for ax, (name, group) in zip(axes.flat, df.groupby("cohort")):
    ax.plot(group["x"], group["y"])
    ax.set_title(name, fontsize=9)
```

The shared axes are what make this work. Without them, each panel has its own
scale. Then the visual comparison means nothing — and it is a common and
convincing way to fool yourself. With eight lines on one panel, you are
reading a tangle. With eight small panels, you are reading eight clear shapes.

> PRODUCTION TIP: Both techniques matter more as the figure matters more. A
> quick exploratory plot can have a legend and some overlap. A figure that will
> be read by someone who was not there when you made it should make sense
> without a key.

### 5.6 Showing uncertainty

{{ch:math-inference}} showed that every measured quantity carries uncertainty.
A plot that shows only single best guesses (point estimates) hides that. Hiding
it is how two models that are really the same come to look different.

```python {tier=C name=error-bands}
ax.plot(x, mean, label="mean")
ax.fill_between(x, mean - 1.96 * se, mean + 1.96 * se, alpha=0.2)
ax.errorbar(x, mean, yerr=1.96 * se, fmt="o", capsize=3)
```

`fill_between` draws a shaded band. It suits a continuous curve, such as a
learning curve averaged over several random seeds, or a metric over time.
`errorbar` draws whiskers. It suits separate categories.

Two rules.

- **Always say what the interval means.** A standard deviation, a standard
  error and a 95% confidence interval are three different widths. A band with
  no stated meaning is just decoration.
- **Show the raw points when there are only a few.** With five runs, plotting
  all five tells the reader more than a mean and a band computed from five
  numbers. It also avoids suggesting a precision that such a small sample
  cannot back up.

> IMPORTANT: When you compare two models, overlapping error bars do *not*
> automatically mean the difference is meaningless. The correct test looks at
> the difference itself. If both models used the same test set, the test should
> be *paired* — comparing them example by example ({{ch:math-inference}}). But
> *non*-overlapping bars are strong evidence that the difference is real. So
> plotting them is a cheap and honest first filter.

### 5.7 Colour

A *colormap* turns numbers into colours. There are three kinds, and using the
wrong one misleads:

- **Sequential** (`viridis`, `magma`) — ordered data running from low to high.
- **Diverging** (`RdBu`, `coolwarm`) — data with a meaningful midpoint, such as
  a correlation or a residual. Put the midpoint of the colour scale on it.
- **Qualitative** (`tab10`) — categories with no order.

> WARNING: Do not use `jet` or `rainbow`. They are not *perceptually uniform*:
> equal steps in value do not look like equal steps in colour. This creates
> false stripes and hides real structure. They also become unreadable in
> greyscale and for readers with the most common forms of colour blindness.
> `viridis` is the default precisely because it is uniform and safe for
> colour-blind readers.

About 8% of men have some form of colour-vision deficiency — roughly one man in
twelve. Never show information by colour alone. Pair it with position, shape,
or a direct label.

## 6. Mathematical Foundation

### 6.1 Anscombe's quartet

There are four datasets with thirteen points each. They are built so that they
all share:

$$
\bar{x} = 9.0, \quad \bar{y} \approx 7.50, \quad
s_x^2 = 11.0, \quad s_y^2 \approx 4.13
$$
$$
r \approx 0.816, \quad \hat{y} = 3.00 + 0.500x
$$ (eq:anscombe-stats)

In plain words: the same average x and y, the same spread of x and y, the same
correlation, and the same best-fit straight line.

Every summary statistic from {{ch:math-covariance}} agrees to two decimal
places. The datasets are:

1. A real straight-line relationship with noise. Here the regression line is
   the right tool.
2. A clean **parabola**. The relationship is exact but curved, so the straight
   line fit is wrong in a consistent way everywhere.
3. A perfect line with **one outlier** pulling the slope away from it.
4. Eleven points at a single x value, plus **one distant point** that alone sets
   the slope. Remove that point and the slope is undefined.

Only the first one justifies reporting a correlation. In the other three, the
number is arithmetically correct and practically meaningless.

{{ch:math-covariance}} made the same point with $Y = X^2$, which has zero
correlation, but from the other direction. There, a real relationship gave a
statistic of zero. Here, four different realities give identical statistics.

$$
\text{summary statistics} \;\not\Rightarrow\; \text{the data}
$$ (eq:stats-not-data)

Going from data to summary loses information. The only way to get it back is
to look.

### 6.2 Why truncating a bar axis lies

A bar chart shows value as **length**. When the axis starts at zero, the ratio
of the drawn lengths equals the ratio of the values:

$$
\frac{L_1}{L_2} = \frac{v_1}{v_2}
$$ (eq:bar-honest)

Now start the axis at $b > 0$. The drawn ratio becomes

$$
\frac{L_1}{L_2} = \frac{v_1 - b}{v_2 - b}
$$ (eq:bar-truncated)

You can make this as large as you like by pushing $b$ toward $\min(v_1, v_2)$,
the smaller of the two values.

A concrete case: two accuracies, 94% and 96%. On an axis starting at zero, the
bars differ in length by about 2%. Start the axis at 93% and one bar is three
times as long as the other. The data has not changed at all. The claim the
picture makes is completely different.

A line or scatter chart does not have this problem. It shows value as
**position**, not length. Position is already relative to whatever range the
axis shows.

### 6.3 Overplotting

Think of a scatter plot of $n$ points in a region that has room for $m$
positions you can tell apart. When $n \gg m$ (far more points than positions),
the plot saturates. After that, adding points changes nothing you can see. A
dense region and a completely full one look the same. So the plot no longer
shows density.

In plain words: once the ink has covered the paper, more ink tells you nothing.

There are three fixes, from small data to large:

- reduce `alpha` (transparency), so overlaps build up into darker areas you can
  see;
- add *jitter* — small random nudges — when values are discrete and stack on
  top of each other;
- switch to a 2-D histogram (`hexbin`), which shows density directly instead of
  relying on overlap.

The tipping point is usually a few thousand points for a panel of normal size.

## 7. Implementation

```python {tier=A name=matplotlib-core}
"""Matplotlib's object model, and the failure modes of section 6.

Renders with the Agg backend so it runs headless, and writes files to a
temporary directory rather than displaying anything.
"""
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")            # must come before importing pyplot
import matplotlib.pyplot as plt
import numpy as np

out_dir = Path(tempfile.mkdtemp(prefix="figs-"))
rng = np.random.default_rng(0)
print(f"backend: {matplotlib.get_backend()}   (headless)")
print(f"writing to: {out_dir}\n")

# --- the object hierarchy ----------------------------------------------------
fig, ax = plt.subplots(figsize=(5, 3))
x = np.linspace(0, 10, 200)
line, = ax.plot(x, np.sin(x), label="sin")     # returns a list; unpack it
ax.set_xlabel("x")
ax.set_ylabel("sin(x)")
ax.set_title("the object-oriented interface")
ax.legend()

print(f"figure : {type(fig).__name__}")
print(f"axes   : {type(ax).__name__}, {len(fig.axes)} on this figure")
print(f"line   : {type(line).__name__}, colour {line.get_color()!r}")
line.set_color("crimson")                       # artists are mutable
print(f"         recoloured to {line.get_color()!r}")
fig.savefig(out_dir / "01-basic.png", dpi=110, bbox_inches="tight")
plt.close(fig)

# --- eq. 18.1: Anscombe's quartet -------------------------------------------
print("\n" + "=" * 66)
print("Anscombe's quartet: identical statistics, four different realities")
print("=" * 66)

anscombe = {
    "I":   ([10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
            [8.04, 6.95, 7.58, 8.81, 8.33, 9.96, 7.24, 4.26, 10.84, 4.82, 5.68]),
    "II":  ([10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
            [9.14, 8.14, 8.74, 8.77, 9.26, 8.10, 6.13, 3.10, 9.13, 7.26, 4.74]),
    "III": ([10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
            [7.46, 6.77, 12.74, 7.11, 7.81, 8.84, 6.08, 5.39, 8.15, 6.42, 5.73]),
    "IV":  ([8, 8, 8, 8, 8, 8, 8, 19, 8, 8, 8],
            [6.58, 5.76, 7.71, 8.84, 8.47, 7.04, 5.25, 12.50, 5.56, 7.91, 6.89]),
}

print(f"{'set':>5} {'mean x':>8} {'mean y':>8} {'var x':>8} {'var y':>8} "
      f"{'corr':>7} {'slope':>7} {'intercept':>10}")
for name, (xs, ys) in anscombe.items():
    xa, ya = np.array(xs, float), np.array(ys, float)
    slope, intercept = np.polyfit(xa, ya, 1)
    print(f"{name:>5} {xa.mean():>8.2f} {ya.mean():>8.2f} "
          f"{xa.var(ddof=1):>8.2f} {ya.var(ddof=1):>8.2f} "
          f"{np.corrcoef(xa, ya)[0,1]:>7.3f} {slope:>7.3f} {intercept:>10.3f}")

print("\nEvery statistic agrees. Now look at them:")
descriptions = {"I": "linear + noise", "II": "a parabola",
                "III": "a line + 1 outlier", "IV": "1 point sets the slope"}
fig, axes = plt.subplots(2, 2, figsize=(8, 6), sharex=True, sharey=True)
for axis, (name, (xs, ys)) in zip(axes.flat, anscombe.items()):
    xa, ya = np.array(xs, float), np.array(ys, float)
    axis.scatter(xa, ya, s=28, zorder=3)
    fit = np.polyfit(xa, ya, 1)
    grid = np.linspace(2, 20, 50)
    axis.plot(grid, np.polyval(fit, grid), lw=1.2, color="crimson")
    axis.set_title(f"{name}: {descriptions[name]}", fontsize=9)
    axis.grid(alpha=0.3)
fig.suptitle("Anscombe's quartet — identical summary statistics")
fig.tight_layout()
fig.savefig(out_dir / "02-anscombe.png", dpi=110, bbox_inches="tight")
plt.close(fig)
for name, desc in descriptions.items():
    print(f"  {name:>3}: {desc}")
print("Only set I justifies reporting a correlation (eq. 18.2).")

# --- eq. 18.4: a truncated bar axis --------------------------------------
print("\n" + "=" * 66)
print("truncated axes exaggerate differences")
print("=" * 66)
models, acc = ["A", "B", "C"], np.array([0.94, 0.96, 0.945])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 3))
ax1.bar(models, acc, color="steelblue")
ax1.set_ylim(0, 1)
ax1.set_title("honest: axis from zero")
ax2.bar(models, acc, color="indianred")
ax2.set_ylim(0.93, 0.97)
ax2.set_title("misleading: truncated axis")
for a in (ax1, ax2):
    a.set_ylabel("accuracy")
fig.tight_layout()
fig.savefig(out_dir / "03-truncated.png", dpi=110, bbox_inches="tight")
plt.close(fig)

b_zero, b_trunc = 0.0, 0.93
ratio_zero = (acc[1] - b_zero) / (acc[0] - b_zero)
ratio_trunc = (acc[1] - b_trunc) / (acc[0] - b_trunc)
print(f"accuracies: A={acc[0]}, B={acc[1]}  (a {acc[1]-acc[0]:.3f} difference)")
print(f"  drawn length ratio, axis from 0.00 : {ratio_zero:.3f}  (eq. 18.3)")
print(f"  drawn length ratio, axis from 0.93 : {ratio_trunc:.3f}  (eq. 18.4)")
print(f"Truncation exaggerates the visual difference "
      f"{ratio_trunc/ratio_zero:.1f}-fold. Same data.")

# --- section 6.3: overplotting hides density --------------------------------
print("\n" + "=" * 66)
print("overplotting")
print("=" * 66)
n = 60_000
xs = rng.normal(size=n)
ys = xs * 0.6 + rng.normal(size=n) * 0.8

fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
axes[0].scatter(xs, ys, s=4)
axes[0].set_title(f"{n:,} points, alpha=1 — saturated")
axes[1].scatter(xs, ys, s=4, alpha=0.02)
axes[1].set_title("alpha=0.02 — density visible")
hb = axes[2].hexbin(xs, ys, gridsize=40, cmap="viridis")
axes[2].set_title("hexbin — density encoded")
fig.colorbar(hb, ax=axes[2], label="count")
fig.tight_layout()
fig.savefig(out_dir / "04-overplotting.png", dpi=110, bbox_inches="tight")
plt.close(fig)
print(f"plotted {n:,} points three ways; only the last two show density")

# --- log scale ----------------------------------------------------------------
epochs = np.arange(1, 101)
loss = 4.0 * np.exp(-epochs / 12) + 0.02 + rng.normal(0, 0.01, 100)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 3))
ax1.plot(epochs, loss); ax1.set_title("linear y"); ax1.set_ylabel("loss")
ax2.plot(epochs, loss); ax2.set_yscale("log"); ax2.set_title("log y")
for a in (ax1, ax2):
    a.set_xlabel("epoch"); a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(out_dir / "05-logscale.png", dpi=110, bbox_inches="tight")
plt.close(fig)
print(f"\nloss fell {loss[0]:.2f} -> {loss[-1]:.3f}")
print("On a linear axis the last 50 epochs look flat; on a log axis the")
print("continuing improvement is visible. Both are the same numbers.")

# --- colormaps ----------------------------------------------------------------
print("\n" + "=" * 66)
print("perceptual uniformity")
print("=" * 66)
grad = np.linspace(0, 1, 256).reshape(1, -1)
fig, axes = plt.subplots(3, 1, figsize=(7, 2.2))
for a, cmap in zip(axes, ["viridis", "jet", "RdBu"]):
    a.imshow(grad, aspect="auto", cmap=cmap)
    a.set_yticks([]); a.set_xticks([])
    a.set_ylabel(cmap, rotation=0, ha="right", va="center", fontsize=9)
fig.suptitle("viridis (uniform) · jet (not) · RdBu (diverging)", fontsize=10)
fig.tight_layout()
fig.savefig(out_dir / "06-colormaps.png", dpi=110, bbox_inches="tight")
plt.close(fig)

# Measure non-uniformity: perceived lightness should change at a constant rate.
for cmap_name in ("viridis", "jet"):
    cmap = matplotlib.colormaps[cmap_name]
    rgb = cmap(np.linspace(0, 1, 256))[:, :3]
    lightness = rgb @ np.array([0.2126, 0.7152, 0.0722])   # luminance
    steps = np.abs(np.diff(lightness))
    # Coefficient of variation is the scale-free measure: the sd of the step
    # sizes relative to their mean. Perfect uniformity would give zero.
    print(f"{cmap_name:<9} lightness step cv = {steps.std()/steps.mean():.3f}")
print("jet's steps are about three times as variable, relative to their own")
print("size, as viridis's. That non-uniformity creates visible bands the data")
print("does not contain, and it is why viridis is the default.")

print(f"\nfigures written: {sorted(p.name for p in out_dir.glob('*.png'))}")
print(f"open figures still held by pyplot: {len(plt.get_fignums())} "
      f"(closed each one — see the production tip)")

import shutil
shutil.rmtree(out_dir, ignore_errors=True)
```

## 8. Practical Example

The diagnostic panel below is the figure you will build again and again. It
shows several views of one model's behaviour, on shared scales, in a single
call.

```python {tier=A name=diagnostic-panel}
"""A model diagnostic panel — the plots this book relies on, in one figure.

Each function takes an `ax` and draws into it, which is what makes them
composable and testable. None of them touch global pyplot state.
"""
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(3)
out_dir = Path(tempfile.mkdtemp(prefix="diag-"))

# --- synthetic "training run" and predictions --------------------------------
epochs = np.arange(1, 61)
train_loss = 2.2 * np.exp(-epochs / 10) + 0.05 + rng.normal(0, 0.015, 60)
val_loss = 2.2 * np.exp(-epochs / 11) + 0.16 + rng.normal(0, 0.02, 60)
val_loss[35:] += np.linspace(0, 0.22, 25)          # overfitting sets in

# The classic case: the truth is quadratic, the model fitted is a straight
# line. Ordinary least squares GUARANTEES the residuals are uncorrelated with
# the fitted values, so every summary statistic is blind to the mis-specification
# by construction — but the residual plot shows it immediately.
n = 900
x = rng.uniform(-10, 10, n)
y_true = 30 + 1.5 * x + 0.35 * x ** 2 + rng.normal(0, 4, n)
slope, intercept = np.polyfit(x, y_true, 1)
y_pred = intercept + slope * x

labels = rng.integers(0, 3, n)
preds = np.where(rng.random(n) < 0.78, labels, rng.integers(0, 3, n))


# --- each plot is a function taking an axes ---------------------------------
def plot_learning_curves(ax, epochs, train, val):
    ax.plot(epochs, train, label="train", lw=1.5)
    ax.plot(epochs, val, label="validation", lw=1.5)
    best = int(np.argmin(val))
    ax.axvline(epochs[best], ls="--", c="grey", lw=1)
    ax.annotate(f"best epoch {epochs[best]}", (epochs[best], val[best]),
                textcoords="offset points", xytext=(8, 14), fontsize=8)
    ax.set_xlabel("epoch"); ax.set_ylabel("loss")
    ax.set_yscale("log")
    ax.set_title("learning curves")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    return best


def plot_residuals(ax, y_true, y_pred):
    resid = y_true - y_pred
    ax.scatter(y_pred, resid, s=6, alpha=0.25)
    ax.axhline(0, c="crimson", lw=1)
    # A smoothed trend makes systematic structure visible.
    order = np.argsort(y_pred)
    k = 60
    smooth = np.convolve(resid[order], np.ones(k) / k, mode="valid")
    ax.plot(y_pred[order][k//2: k//2 + len(smooth)], smooth,
            c="crimson", lw=1.6, label="local mean")
    ax.set_xlabel("predicted"); ax.set_ylabel("residual")
    ax.set_title("residuals vs fitted")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)


def plot_distribution(ax, values, label):
    ax.hist(values, bins=40, alpha=0.75, edgecolor="white", linewidth=0.4)
    ax.axvline(np.mean(values), c="crimson", lw=1.4, label=f"mean {np.mean(values):.1f}")
    ax.axvline(np.median(values), c="darkorange", lw=1.4, ls="--",
               label=f"median {np.median(values):.1f}")
    ax.set_xlabel(label); ax.set_ylabel("count")
    ax.set_title(f"distribution of {label}")
    ax.legend(fontsize=8)


def plot_confusion(ax, labels, preds, classes=("A", "B", "C")):
    k = len(classes)
    cm = np.zeros((k, k), dtype=int)
    for t, p in zip(labels, preds):
        cm[t, p] += 1
    normed = cm / cm.sum(axis=1, keepdims=True)
    im = ax.imshow(normed, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(k), classes); ax.set_yticks(range(k), classes)
    ax.set_xlabel("predicted"); ax.set_ylabel("true")
    ax.set_title("confusion matrix (row-normalised)")
    for i in range(k):
        for j in range(k):
            # Contrast-aware text colour: never encode by colour alone.
            ax.text(j, i, f"{normed[i,j]:.2f}", ha="center", va="center",
                    fontsize=8,
                    color="white" if normed[i, j] > 0.5 else "black")
    return im, cm


# --- compose them ------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(10, 7.5))
best_epoch = plot_learning_curves(axes[0, 0], epochs, train_loss, val_loss)
plot_residuals(axes[0, 1], y_true, y_pred)
plot_distribution(axes[1, 0], y_true, "target")
im, cm = plot_confusion(axes[1, 1], labels, preds)
fig.colorbar(im, ax=axes[1, 1], fraction=0.046, label="fraction of true class")
fig.suptitle("model diagnostics", fontsize=13)
fig.tight_layout()
path = out_dir / "diagnostics.png"
fig.savefig(path, dpi=120, bbox_inches="tight")
plt.close(fig)

print(f"wrote {path.name} ({path.stat().st_size/1024:.0f} KB)")

# --- what each panel actually told us ----------------------------------------
print(f"\nlearning curves : validation loss bottoms at epoch "
      f"{epochs[best_epoch]} then rises")
print(f"                  train {train_loss[best_epoch]:.3f} vs "
      f"val {val_loss[best_epoch]:.3f} at that point; by epoch 60 the gap is "
      f"{val_loss[-1] - train_loss[-1]:.3f}")
print("                  -> classic overfitting; stop early (Chapter 58)")

resid = y_true - y_pred
edges = np.linspace(y_pred.min(), y_pred.max(), 7)
binned = [resid[(y_pred >= edges[i]) & (y_pred < edges[i + 1])].mean()
          for i in range(6)]
print(f"\nresiduals       : mean residual across six bins of fitted value:")
print(f"                  {np.round(binned, 1).tolist()}")
print("                  -> a clear U. High at both ends, negative in the")
print("                     middle: the model has missed a curvature.")
print(f"\n                  and yet corr(residual, fitted) = "
      f"{np.corrcoef(y_pred, resid)[0, 1]:+.4f}")
print("                  Least squares GUARANTEES that correlation is zero,")
print("                  so no summary statistic of the residuals could ever")
print("                  reveal this. Only the plot does (Chapter 32).")

print(f"\nconfusion       : per-class recall "
      f"{np.round(np.diag(cm) / cm.sum(axis=1), 3).tolist()}")
print(f"                  overall accuracy {np.trace(cm)/cm.sum():.3f}")

import shutil
shutil.rmtree(out_dir, ignore_errors=True)
print(f"\ncleaned up. open figures: {len(plt.get_fignums())}")
```

## 9. Common Mistakes

**Using the `pyplot` state machine in reusable code.** Pass an `ax` instead.

**Not closing figures in a loop.** `pyplot` keeps a reference to each one. A
plot per epoch leaks memory over a long run.

**Forgetting `matplotlib.use("Agg")` before importing pyplot.** Scripts fail on
machines with no display, and the error message is confusing.

**Cutting off a bar chart's axis.** This exaggerates differences by
{{eq:bar-truncated}}.

**Using `jet` or `rainbow`.** They are not perceptually uniform, so they invent
structure that is not there.

**Showing information by colour alone.** This fails for colour-blind readers
and in greyscale.

**Comparing panels on different scales.** Use `sharex`/`sharey`.

**Plotting only summary statistics.** Remember Anscombe's quartet.

**Overplotting without alpha or binning.** Beyond a few thousand points, the
plot stops showing density.

**Using a linear axis for data spanning orders of magnitude.** Loss curves,
latencies and learning rates all want a log axis.

**Pie charts with more than three slices.** Angles are hard to compare by eye.
A sorted bar chart is better in every case.

## 10. Connection to Previous Chapters

{{ch:py-pandas}} and {{ch:py-numpy}} provide the data structures that
Matplotlib takes in. {{ch:math-covariance}} provides the summary statistics
that Anscombe's quartet defeats. This chapter is the visual partner of that
chapter's $Y = X^{2}$ counterexample. {{ch:math-functions}} explains why log
scales suit data spanning orders of magnitude.

Looking ahead: {{ch:ds-eda}} makes visualisation the main tool of exploratory
data analysis. {{ch:ml-metrics}} uses learning curves and confusion matrices as
standard checks. {{ch:ds-causation}} uses plots to expose the confounding (a
hidden third factor) that correlations hide. {{ch:ops-observability}} extends
these ideas to monitoring dashboards.

{{cite:hunter2007}} introduced Matplotlib.

## 11. Exercises

**Beginner**

1. Create a figure with one axes. Plot $y = x^{2}$ for $x \in [-5, 5]$, with
   labelled axes and a title.
2. Make a 2×2 grid of subplots with shared axes.
3. Plot a histogram of 1,000 samples from a normal distribution, using 30 bins.
4. Save a figure as both PNG and SVG. When would you prefer each one?
5. Set a y-axis to log scale. Describe what changes.

**Intermediate**

6. Reproduce Anscombe's quartet. Check that the statistics agree to two
   decimal places.
7. Build the cut-off-axis comparison. Compute how much it exaggerates, using
   {{eq:bar-truncated}}.
8. Plot 100,000 points in three ways — plain, with alpha, and with hexbin. Say
   at what point count the plain scatter stops being informative.
9. Write `plot_learning_curves(ax, ...)` so that it takes an axes. Call it twice,
   into two different panels of one figure.
10. Make a diverging heatmap of a correlation matrix, with the colour scale
    centred correctly at zero.
11. Add value labels to a bar chart. Place them so they are readable whatever
    the bar height.

**Advanced**

12. Measure how uneven `jet` is compared with `viridis` by computing the steps
    in lightness. Find the worst-case ratio.
13. Write a function that spots likely overplotting from the data and the panel
    size, and recommends alpha or hexbin.
14. Build a figure with an inset that zooms in on a region of interest.
15. Simulate the three common forms of colour blindness on a figure. Check that
    yours still works in all of them.

**Implementation**

16. Build a reusable `diagnostics(fig, y_true, y_pred)` that produces a report
    with four panels. Make each panel a separate function you can test.
17. Write a plotting function and a test that checks properties of the returned
    artists — number of lines, axis labels, limits — without rendering
    anything.
18. Animate gradient descent on a 2-D surface ({{ch:math-optimization}}), and
    save it as frames.
19. Take a chart you have made and make a deliberately misleading version. Then
    write down every trick you used.

**Reasoning**

20. Summary statistics are compact but lose information. Plots are rich but
    open to interpretation. When is each the right thing to report?
21. Should cut-off axes ever be used? Make the best case in their defence.

## 12. Chapter Summary

A Figure is the canvas. An Axes is one plot on it. Use the object-oriented
interface — `fig, ax = plt.subplots()`, then methods on `ax`. The `pyplot`
state machine relies on a global "current figure", and that makes plotting
functions impossible to combine safely.

The chart type follows from the question. Bar charts show value as length, so
they must start at zero. Cutting off the axis changes the drawn ratio from
$v_1/v_2$ to $(v_1 - b)/(v_2 - b)$. That can blow a small difference up
several times over without changing a single number. Line and scatter charts
show position, so this does not affect them.

Anscombe's quartet is four datasets with identical means, variances,
correlations and regression lines that look nothing alike. One is a real
straight-line relationship. One is a parabola. One is a line with an outlier.
In the last, a single point decides the slope. Summary statistics do not pin
down the data. Only looking shows the difference.

Beyond a few thousand points, a scatter plot fills up and stops showing
density. Reduce alpha, add jitter, or switch to hexbin.

Log scales are correct whenever data spans orders of magnitude. That covers
loss curves, latencies, learning rates and model sizes.

Colormaps come in sequential, diverging and qualitative kinds. Using the wrong
kind misleads. Avoid `jet`. It is not perceptually uniform, so it draws stripes
that are not in the data. It also fails in greyscale and for colour-blind
readers.

To run without a display, set the `Agg` backend before importing `pyplot`. Close
figures yourself inside loops. `pyplot` keeps every figure it creates, which is
a real memory leak in a training run that saves a plot per epoch.
