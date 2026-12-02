---
id: mm-layout
number: 125
part: XIII
tier: full
status: draft
requires: [mm-ocr, mm-vit, rag-ingestion, rag-structured, math-derivatives]
provides: [two-dimensional-position, layout-aware-encoding, table-structure-recovery,
           chart-value-error, derived-quantity-amplification, chart-to-table,
           form-key-value-association]
citations: [huang2022layoutlmv3, masry2022chartqa, mathew2021docvqa,
            kim2022donut, wang2024qwen2vl, li2023bird]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why the meaning of a form lives in its **2D geometry**: where things sit on the page,
  left and right, up and down.
- Show that *linearising* a page destroys that meaning. Linearising means flattening the page into
  one long line of text in a fixed reading order. It does not just weaken the meaning; it destroys
  it.
- Describe what a *layout-aware encoder* adds. (An *encoder* is the part of a model that turns its
  input into numbers it can work with.) You will see why 2D position must go *into* the model as
  input, not be patched on afterwards by a rule of thumb.
- Say why recovering the structure of a table is the hardest, least glamorous problem in document
  AI.
- Derive **derived-quantity amplification**. This is the rule for how a small error in reading two
  numbers grows when you subtract them. You will use it to explain why a chart-reading model gets
  single values right and differences wrong.
- Choose to extract a chart into a table, rather than ask questions of the chart directly, for the
  right reason.

## 2. Why This Matters

{{ch:mm-ocr}} got the characters off the page. This chapter is about everything that was carried
by *where the characters were*. For forms, tables and charts, that is most of the meaning.

**A form is a 2D object and a sequence of tokens is a 1D one.** (A *token* is a small piece of
text, such as a word or part of a word.) Turning one into the other loses information in a
specific way you can measure. {{sec:9-practical-example}} builds forms where every single character
is read perfectly. Then it measures *label–value association*: whether each value gets matched to
the right label, such as "Invoice Number" to "INV-2291". It does this with both representations. On
a form with one column, where each value sits under its label, reading order scores **1.000**,
which means perfect. On the two-column layout that most real forms use, it scores exactly
**0.500**: half right. The same task done from 2D coordinates scores **1.000**.

**The 0.500 is not noise. It is the exact mechanism.** Both columns share the same baselines (the
lines the text sits on). So the usual reading rule goes "band by band, then left to right". That
rule puts both labels in one band and both values in the next: `label_A, label_B, value_A,
value_B`. The next value after `label_A` is the right one. The next value after `label_B` belongs
to the *other column*. So you get half right by luck, whatever the number of fields.

The second half of the chapter is about charts. There, errors in *perception* (seeing) and in
*arithmetic* (calculating) multiply together. {{sec:9-practical-example}} finds that reading a value
one pixel off gives a relative error of **0.0046** on a single value, under half a per cent. But it
gives **0.089** on a *difference* of two close values, nearly 9%. That is a factor of **19** from
the very same reading. The reason is that {{eq:derived-quantity-amplification}} divides by a small
number.

**"What is X?" is a well-conditioned question. "How much bigger is X than Y?" is not, even on the
same chart from the same measurement.** *Well-conditioned* means a small error in the input gives
only a small error in the answer. *Ill-conditioned* means a small input error can produce a large
error in the answer.

{{maturity:MATURE}} Layout-aware encoders ({{cite:huang2022layoutlmv3}}). {{maturity:EMERGING}}
General VLMs (vision-language models) that handle layout without being told to
({{cite:wang2024qwen2vl}}). This works, but it removes the in-between output you could have
inspected.

## 3. Prerequisites

This chapter leans on five earlier chapters.

- {{ch:mm-ocr}} gives you the tokens and their coordinates (where each sits on the page).
- {{ch:rag-ingestion}} gives {{eq:naive-reading-order}} and {{eq:table-recoverability}}. This
  chapter makes both of them precise.
- {{ch:mm-vit}} gives {{eq:patch-compression}}, which decides whether small text in a table can be
  read at all.
- {{ch:rag-structured}} covers what to do once you have recovered a table.
- {{ch:math-derivatives}} covers *error propagation*: how errors in inputs carry through into a
  result you calculate from them.

## 4. Intuitive Explanation

### In a form, position is the meaning

```text
   Invoice Number            Order Date
   INV-2291                  2026-03-04
```

Which value belongs to which label? A person answers instantly, from the geometry: `INV-2291` is
*below* `Invoice Number`. There is no clue in the language itself. The two strings have no link
that a language model could work out. If you swapped them, the text would read just as well.

**Now flatten it.** The reading order becomes `Invoice Number`, `Order Date`, `INV-2291`,
`2026-03-04`. The link between label and value is gone. Worse, a wrong but believable link is
sitting right there: `Order Date → INV-2291` are next to each other as a pair.

{{sec:9-practical-example}} measures exactly this, at **0.500**. And that number comes from the
structure of the layout, not from an experiment that could have gone differently.

**Notice what kind of failure this is.** It is not an OCR failure: every character was read
correctly. It is not a model failure: no model has even run yet. It is a **representation failure
that happened during flattening**, before any clever processing. Nothing later can undo it,
because the information is no longer there. It is like photocopying a map with only the place
names and none of the positions: no amount of skill can tell you which town is north of which.

### What layout-aware encoding does

{{cite:huang2022layoutlmv3}}'s answer is simple once you hear it: **stop throwing the coordinates
away.** Each token's *embedding* (the list of numbers that represents it inside the model) gets its
*bounding box* added. A bounding box is the rectangle around the token on the page. So the model
sees $(\text{text}, x, y, w, h)$ rather than $(\text{text}, \text{position in
sequence})$. Here x and y give where the box is, and w and h give its width and height.

That is a change to the *input*, not a fix-up afterwards, and the difference matters. A rule of
thumb that rebuilds the links after flattening is guessing from a copy that has already lost
information. A model given the coordinates is reading the real thing.

### Tables are harder than they look and get less attention than they deserve

A table is a 2D grid. Its meaning comes from **alignment**: each cell means what it means because
of the row and column it sits in. Recovering that from a page needs you to:

1. find where the table starts and ends,
2. find the row and column boundaries, often with **no ruling lines at all** (no printed lines
   between cells),
3. handle merged cells, headers that span several rows, and cells whose text wraps onto a second
   line,
4. decide which rows are headers.

Step 2 is where it breaks. A table with no lines is defined only by *whitespace alignment*: the
gaps line up to form invisible columns. And whitespace alignment is exactly what gets ruined by a
slightly tilted scan, a *proportional font* (where letters have different widths, so columns of
text do not line up neatly), or a wrapped cell.

**And a table that is nearly recovered is worse than one that failed completely.** A misaligned
cell produces a perfectly well-formed row with the wrong values in it. That is {{ch:mm-ocr}}'s
silent-error problem, now at the level of structure. A failed table is obviously broken; a
nearly-right table looks fine and lies to you.

### Charts multiply two error sources

A chart stores numbers as pixels. Reading a chart is a **measurement**, like reading a ruler. So it
has an error bar (a range of uncertainty). The questions in {{cite:masry2022chartqa}} then do
arithmetic on what was read.

The measurement itself is good: about half a per cent of error on a single value. The arithmetic
is where things go wrong, and only for certain questions:

> **A difference of two close values is ill-conditioned.** The absolute error stays the same, but
> the number you divide by gets small, so the relative error explodes. **A ratio is not
> ill-conditioned**, because what you divide by is the height of a bar, not a small difference.

{{sec:9-practical-example}} measures a value error of 0.0046, a ratio error of 0.0066, and a
difference error of **0.089**. The ratio sits right next to the single value. Only the difference
blows up. That comes from the *arithmetic*, not from the chart or the model. An everyday version:
if two friends are each about 170 cm tall and you measure each to within 1 cm, you know their
heights well. But if one is 171 and the other 170, your 1 cm errors can completely swamp the 1 cm
gap between them.

**This explains how chart models are reported to behave.** They describe trends correctly. They
give believable values. And they get comparisons of similar bars wrong, in the same confident tone
of voice.

### The axis-truncation surprise

A *truncated axis* starts above zero, for example 80–100 instead of 0–100. It is the classic trick
for making a chart mislead people, because small differences look huge. But it also makes the chart
**more precise to read**. The same number of pixels now covers a smaller range of values, so each
pixel stands for less. Measured: a relative error of **0.0004** against **0.0046**, a factor of ten
better.

**So it helps a model reading pixels and misleads a human reading impressions, at the same time.**
There are two different kinds of reader, and the chart cannot serve both.

## 5. Formal Explanation

### 5.1 What linearisation discards

A page is a set of tokens with geometry, $\{(t_i, x_i, y_i, w_i, h_i)\}$. Each token has its text
and its box. Linearisation is a map

$$ \mathcal{L}: \{(t_i, x_i, y_i, \dots)\} \longmapsto (t_{\sigma(1)}, \dots, t_{\sigma(n)}) $$ (eq:reading-order-loses-2d)

This map is **not injective**. *Injective* means different inputs always give different outputs.
Here, many different geometries produce the same sequence. So suppose some property of the
geometry differs between two pages that flatten to the same sequence. Then that property is
*unrecoverable* from the sequence. You cannot get it back.

Matching keys to values in a form is exactly such a property. That is why
{{sec:9-practical-example}}'s 1D method cannot do better than chance plus luck on the two-column
layout. **This is an argument about information, not about modelling.** No cleverer model can fix
it, because the information is not in its input.

### 5.2 The two-column failure, exactly

For a two-column form whose columns share baselines, "band by band, then left to right" gives this
for each pair of rows:

$$ \text{seq} = (\ell_A,\, \ell_B,\, v_A,\, v_B) $$

Now use the rule "link a label with the next value token". It gives $\ell_A \to v_A$ (correct) and
$\ell_B \to v_A$ (wrong). So

$$ \text{accuracy} = \tfrac{1}{2} \quad \text{independent of the number of fields} $$ (eq:two-column-half)

{{eq:two-column-half}} is why the measured rows for 4 pairs and 10 pairs are identical.

### 5.3 Layout-aware encoding

$$ e_i = \underbrace{E_{\text{tok}}(t_i)}_{\text{what}} + \underbrace{E_x(x_i) + E_y(y_i) + E_w(w_i) + E_h(h_i)}_{\text{where}} $$ (eq:2d-position-embedding)

Compare this with {{ch:mm-vit}}'s {{eq:patch-embedding}}. Both add position to content. The
difference is that a document's positions are *continuous and meaningful*. They can take any value,
and they tell you something. In a vision transformer, the position is just an index into a fixed
grid.

**{{eq:2d-position-embedding}} makes the geometry an input.** So the non-injectivity of
{{eq:reading-order-loses-2d}} never comes into play: nothing was squashed together.

### 5.4 Table structure

A recovered table is a function from the page's tokens to cells:

$$ \tau: t_i \longmapsto (r, c), \qquad \text{meaning}(t_i) = f\big(t_i,\, \text{header}(c),\, \text{header}(r)\big) $$ (eq:table-cell-addressing)

So a token's meaning depends on **two other tokens found by geometry**: its column header and its
row header. An error in $\tau$ does not damage one value. It gives the value the wrong label:

$$ \tau(t_i) = (r, c') \text{ instead of } (r, c) \;\Longrightarrow\; \text{a valid-looking value under the wrong header} $$ (eq:table-misalignment-silent)

**{{eq:table-misalignment-silent}} is why table extraction errors are dangerous, not just
annoying.** It is {{ch:mm-ocr}}'s argument about silent numeric errors, one level higher up.

### 5.5 Chart reading as measurement

Take an axis that covers $[y_{\min}, y_{\max}]$ over $P$ pixels. A value is read at pixel $p$ with
an error of $\delta$ pixels:

$$ \hat{v} = y_{\min} + \frac{p + \delta}{P}(y_{\max} - y_{\min}), \qquad \sigma_v = \frac{\delta}{P}(y_{\max} - y_{\min}) $$ (eq:chart-value-error)

The **absolute** error depends on how wide a range the axis covers. The relative error on a value
$v$ is $\sigma_v / v$. Truncating the axis shrinks the range, so it shrinks
$\sigma_v$. Measured: a factor of ten.

### 5.6 Derived-quantity amplification

Take $d = v_1 - v_2$, where the two reading errors are independent:

$$ \sigma_d = \sqrt{2}\,\sigma_v, \qquad \frac{\sigma_d}{|d|} = \frac{\sqrt{2}\,\sigma_v}{|v_1 - v_2|} $$ (eq:derived-quantity-amplification)

**The top of the fraction grew a little, and the bottom can be as small as you like.** Take bars
that differ by 4% of the axis range. Then $|d| \approx 0.04\,(y_{\max}-y_{\min})$, and the
relative error is $\sqrt{2}\delta / (0.04 P)$. At $\delta = 1$, $P = 400$, that gives
$0.088$, against the measured **0.089**. In plain words: a gap that small turns a half-per-cent
reading error into a nearly nine-per-cent error.

For a ratio $r = v_1/v_2$:

$$ \frac{\sigma_r}{r} = \sqrt{\left(\frac{\sigma_v}{v_1}\right)^2 + \left(\frac{\sigma_v}{v_2}\right)^2} \approx \sqrt{2}\,\frac{\sigma_v}{v} $$ (eq:ratio-conditioning)

**What you divide by is a bar height, not a difference.** So a ratio stays well-conditioned.
Measured: 0.0066, against the single value's 0.0046. That is a factor of $\sqrt{2}$ (about 1.41),
exactly as {{eq:ratio-conditioning}} predicts.

### 5.7 The comparison question

"Which bar is taller?" depends only on $\text{sign}(\hat{d})$, that is, only on whether the
measured difference is positive or negative. So

$$ \Prob[\text{correct}] = \Phi\!\left(\frac{|d|}{\sqrt{2}\,\sigma_v}\right) $$ (eq:comparison-accuracy)

Here the Φ symbol is the normal (bell-curve) cumulative distribution: it turns "how many error
widths apart are the bars" into a probability. This depends only on the *pixel* geometry. **Axis
truncation does not change it.** The measurement confirms this exactly: 0.972 for both axes at one
pixel of error, and 0.918 for both at three pixels.

## 6. Mathematical Foundation

### 6.1 The amplification factor, worked

Take $P = 400$ px, $\delta = 1$ px, an axis from $0$–$100$, and bars near $v = 60$ that differ
by $\Delta = 4$:

$$ \sigma_v = \frac{1}{400}\times 100 = 0.25, \qquad \frac{\sigma_v}{v} = \frac{0.25}{60} = 0.0042 $$

The measured value is **0.0046**. (It is a little higher because the sample averages over bars of
different heights, so the average of $1/v$ is bigger than $1/\bar{v}$; short bars pull it up.)

$$ \frac{\sigma_d}{|d|} = \frac{\sqrt{2}\times 0.25}{4} = 0.088 $$

The measured value is **0.089**. The amplification is the ratio of the two:

$$ \frac{\sigma_d/|d|}{\sigma_v/v} = \sqrt{2}\,\frac{v}{|d|} = \sqrt{2}\times\frac{60}{4} \approx 21 $$ (eq:amplification-factor)

The measured factor is **19**.

**{{eq:amplification-factor}} is the number to remember.** The amplification is
$\sqrt 2$ times the ratio of the value to the difference. Bars within 5% of each other amplify the
error by roughly 30.

### 6.2 When is a comparison trustworthy?

Run {{eq:comparison-accuracy}} backwards for 99% accuracy. You need
$|d| / (\sqrt2 \sigma_v) \ge 2.33$. (The 2.33 is how many standard deviations of a bell curve
cover 99% of it on one side.) That gives:

$$ |d| \ge 2.33\sqrt{2}\,\frac{\delta}{P}(y_{\max}-y_{\min}) = 3.3\,\frac{\delta}{P}(y_{\max}-y_{\min}) $$ (eq:trustworthy-comparison)

At $\delta = 1$, $P = 400$: the bars must differ by **0.8% of the axis range**. At
$\delta = 3$: **2.5%**.

**That is a rule you can use.** Look at the chart. If the two bars differ by less than a few per
cent of the axis height, the model's confident comparison is a coin that is only slightly
weighted.

> **MATH NOTE:** {{eq:comparison-accuracy}} assumes the reading errors are independent and follow a
> *Gaussian* (bell-curve) shape. That is optimistic in one specific way. A model reading a chart
> may make *correlated* errors on the two bars. For example, if it misreads the axis, both bars
> are off in the same way. Correlation would actually help the difference, because the shared error
> cancels when you subtract. It would not change the ratio much. So the measured amplification is
> the worst case within this model. The direction of the assumption is stated openly rather than
> hidden.

### 6.3 Why tables resist the same treatment

{{eq:table-cell-addressing}} makes a cell's meaning depend on its headers. So the accuracy of table
extraction is a *joint* property: every cell in a row has to be right at once.

$$ \Prob[\text{row correct}] = \prod_{c} \Prob[\tau(t_c) = (r,c)] $$ (eq:table-row-accuracy)

This is {{ch:mm-ocr}}'s {{eq:field-error-amplification}}, with columns instead of characters.
**A 12-column table needs each cell to be placed correctly 0.999 of the time to get 99% of rows
right.** That is one mistake in a thousand cells. And a nearly-aligned table produces the
valid-looking wrong rows of {{eq:table-misalignment-silent}}.

## 7. Internal Mechanics

```mermaid {#fig:layout-paths caption="Three ways to consume a page, and what each keeps. The top path discards geometry at the linearise step (eq:reading-order-loses-2d) and cannot recover it. The middle path keeps coordinates as model input (eq:2d-position-embedding). The bottom path never separates content from layout, and never produces an inspectable intermediate."}
flowchart TB
    P["page image"] --> O["OCR: tokens + boxes"]
    O --> L["linearise to reading order"]
    L --> T["text sequence"]
    T --> M1["language model"]
    O --> LA["keep (token, x, y, w, h)"]
    LA --> M2["layout-aware encoder<br/>(cite:huang2022layoutlmv3)"]
    P --> V["VLM reads pixels<br/>(cite:wang2024qwen2vl)"]
    L -.->|"NOT injective:<br/>geometry is gone"| T
    M1 --> A["answer"]
    M2 --> A
    V --> A
```

### 7.1 Getting a table out, in order of effort

| Approach | Works when | Fails when |
|---|---|---|
| ruling-line detection | the table has lines | most tables do not |
| whitespace projection ({{ch:rag-ingestion}}) | consistent alignment | skew, proportional fonts, wrapped cells |
| learned table structure model | trained on your table style | unusual headers, merged cells |
| VLM emits the table directly | anything it can read | no intermediate to check; silent misalignment |

**Add a validation step, whichever approach you choose.** {{eq:table-misalignment-silent}} means
the failure does not show in the output. The cheapest useful check is arithmetic: **do the columns
that should add up actually add up?**

### 7.2 Charts: read the data, not the picture

Here are the options in order of preference, with the reason for each:

1. **Get the underlying data.** If the numbers exist in a table, a CSV file or a database,
   {{ch:rag-structured}} says to query them directly. Then there is no measurement error at all.
2. **Extract the chart into a table.** Have the model write out the data series once. Inspect it.
   Then compute your answers from those numbers. The reading error happens **once, and where you
   can see it**.
3. **Ask questions of the image directly.** Now the reading happens out of sight, separately,
   inside every single question. And {{eq:derived-quantity-amplification}} applies with no limit.

**Option 2 is under-used, and it is usually the right default.** It turns an error you cannot
measure into an artefact you can measure. It is the same argument as {{ch:mm-ocr}}'s text layer.

### 7.3 What a general VLM changed here

{{cite:wang2024qwen2vl}}'s *dynamic resolution* (letting the model look at an image at whatever
size it really is) made it practical to feed in a whole page at a resolution where small text can
be read. That removed the main reason document work needed a specialist pipeline.

**What it did not remove is the artefact argument.** A VLM handles layout on its own, and does it
correctly. But it produces no map of cells, no coordinates, and nothing to check. So the silent
failures of {{eq:table-misalignment-silent}} go from hard to detect to impossible to detect.

## 8. Implementation

```python {tier=A name=two-dimensional-position}
"""In a form, position IS the meaning -- and reading order destroys it.

ch:rag-ingestion showed that flattening a page to a token sequence scrambles
multi-column text. This listing measures the sharper version of the same problem:
in a form, the ASSOCIATION between a label and its value is carried entirely by
2D geometry, and a 1D reading order does not encode geometry at all
(eq:reading-order-loses-2d).

Two layouts are compared. In a stacked form the value sits directly below its
label, so reading order happens to put them adjacent and 1D works by luck. In a
two-column form -- two independent label/value columns side by side, which is what
most real forms look like -- reading order interleaves the columns and the luck
runs out.
"""
import numpy as np

rng = np.random.default_rng(83)

N_FORM = 3000
PAGE_W, PAGE_H = 600.0, 800.0
LINE_H = 34.0


def stacked_form(n_pairs):
    """Label on one line, value on the next. One column."""
    toks = []
    y = 60.0
    for i in range(n_pairs):
        toks.append({"kind": "label", "id": i, "x": 70.0, "y": y})
        toks.append({"kind": "value", "id": i, "x": 70.0, "y": y + LINE_H})
        y += 2.4 * LINE_H
    return toks


def two_column_form(n_pairs):
    """Two side-by-side columns, each with the value BELOW its label and the
    two columns sharing baselines -- the layout most real forms use.

    This is the case where linearisation breaks. Band-then-left-to-right puts
    both labels in one band and both values in the next, so the sequence reads
    label_A, label_B, value_A, value_B: the token after label_B is not its own
    value (eq:two-column-half).
    """
    toks = []
    per_col = (n_pairs + 1) // 2
    y0 = 60.0
    for k in range(per_col):
        y = y0 + k * 2.6 * LINE_H
        for c, x in ((0, 70.0), (1, 350.0)):
            i = c * per_col + k
            if i >= n_pairs:
                continue
            toks.append({"kind": "label", "id": i, "x": x, "y": y})
            toks.append({"kind": "value", "id": i, "x": x, "y": y + LINE_H})
    return toks


def jitter(toks):
    for t in toks:
        t["x"] += rng.normal(scale=3.0)
        t["y"] += rng.normal(scale=2.0)
    return toks


def reading_order(toks, band=18.0):
    """Group tokens into horizontal bands, then sort left-to-right within each --
    the standard 1D linearisation (ch:rag-ingestion, eq:naive-reading-order)."""
    ts = sorted(toks, key=lambda t: t["y"])
    out, cur, y0 = [], [], None
    for t in ts:
        if y0 is None or abs(t["y"] - y0) <= band:
            cur.append(t)
            y0 = t["y"] if y0 is None else y0
        else:
            out.extend(sorted(cur, key=lambda z: z["x"]))
            cur, y0 = [t], t["y"]
    out.extend(sorted(cur, key=lambda z: z["x"]))
    return out


def assoc_1d(toks):
    """Associate each label with the next VALUE token in reading order."""
    seq = reading_order(toks)
    ok = tot = 0
    for i, t in enumerate(seq):
        if t["kind"] != "label":
            continue
        tot += 1
        for u in seq[i + 1:]:
            if u["kind"] == "value":
                ok += int(u["id"] == t["id"])
                break
    return ok / max(tot, 1)


def assoc_2d(toks):
    """Associate each label with the nearest value to its RIGHT or BELOW,
    using actual page coordinates."""
    labels = [t for t in toks if t["kind"] == "label"]
    values = [t for t in toks if t["kind"] == "value"]
    ok = 0
    for t in labels:
        best, bd = None, 1e18
        for u in values:
            dx, dy = u["x"] - t["x"], u["y"] - t["y"]
            if dx < -20 or dy < -20:                 # not right of, not below
                continue
            # Anisotropic distance: same-line to the right is cheapest, then
            # directly below. This encodes how forms are actually read.
            d = (dx / 3.0) ** 2 + dy ** 2 if abs(dy) < 20 else dx ** 2 + (dy * 1.4) ** 2
            if d < bd:
                best, bd = u, d
        ok += int(best is not None and best["id"] == t["id"])
    return ok / max(len(labels), 1)


print(f"{N_FORM} synthetic forms, positions jittered\n")
print(f"{'layout':<22}{'pairs':>7}{'1D reading order':>20}{'2D coordinates':>18}")
print("-" * 67)

res = {}
for name, builder in (("stacked (1 column)", stacked_form),
                      ("two-column", two_column_form)):
    for n_pairs in (4, 10):
        a1 = a2 = 0.0
        for _ in range(N_FORM // 2):
            toks = jitter(builder(n_pairs))
            a1 += assoc_1d(toks)
            a2 += assoc_2d(toks)
        m = N_FORM // 2
        res[(name, n_pairs)] = (a1 / m, a2 / m)
        print(f"{name:<22}{n_pairs:>7}{a1 / m:>20.3f}{a2 / m:>18.3f}")

s = res[("stacked (1 column)", 10)]
t = res[("two-column", 10)]
print(f"""
The stacked rows are where 1D reading order looks fine: {s[0]:.3f} against the
2D method's {s[1]:.3f}. That is not because the sequence encodes the
relationship. It is because in a single-column stacked form the value happens to
be the very next token, so "next token in reading order" and "the value belonging
to this label" coincide. The 1D method is right for the wrong reason, and a
benchmark built from stacked forms would report it as solved.

The two-column rows are the same task on the layout most real forms use, and 1D
collapses to {t[0]:.3f} while the 2D method holds {t[1]:.3f}. The 0.500 is not
noise; it is the mechanism, exactly.

Both columns share baselines, so band-then-left-to-right puts BOTH labels in one
band and BOTH values in the next. The sequence reads label_A, label_B, value_A,
value_B. The next value token after label_A is value_A, which is right. The next
value token after label_B is also value_A, which is wrong. Half the pairs
associate correctly by luck and half do not, at any number of pairs -- which is
why the 4-pair and 10-pair rows are identical.

Note what this is not. It is not an OCR failure -- every token was recognised
perfectly here. It is not a model failure -- no model has run. It is a
REPRESENTATION failure that happened during flattening, before anything
intelligent was applied, and no downstream component can undo it because the
information is gone (eq:reading-order-loses-2d).

That is the argument for layout-aware models (cite:huang2022layoutlmv3): keep the
2D coordinates as an input rather than discarding them in favour of a sequence.
The token embedding gains x and y, and the model can learn that a value below a
label belongs to it, which is a fact about forms that no amount of language
modelling recovers from a scrambled sequence.

And it explains a specific reported failure. A document pipeline that scores well
on paragraph-shaped text and badly on forms is usually not worse at forms -- it is
using a representation that discarded what forms are made of.""")
```

The first listing is about structure that gets destroyed. The second is about structure that
survives, but is then measured badly.

```python {tier=A name=chart-value-amplification}
"""Reading a chart: why the trend is easy and the numbers are not.

A chart encodes numbers as PIXELS, so reading one is a measurement, and every
measurement has an error bar. cite:masry2022chartqa's questions mostly ask for
arithmetic over values that must first be read off the plot, which makes chart
question answering a perception problem and a reasoning problem multiplied
together (eq:chart-value-error).

The interesting part is not the error on a single value -- that is small. It is
what happens when the answer is a DIFFERENCE or a RATIO of two read values, where
the errors do not cancel and the denominator can be small
(eq:derived-quantity-amplification).

This listing simulates reading bar heights to a fixed pixel precision and
measures the error in the value, the difference, the ratio, and in the plain
comparison "which bar is taller".
"""
import numpy as np

rng = np.random.default_rng(89)

N = 200000
PLOT_PX = 400.0                 # pixels of vertical plot area


def read_values(y_min, y_max, true_vals, pixel_err):
    """Convert values to pixels, add a reading error, convert back
    (eq:chart-value-error)."""
    span = y_max - y_min
    px = (true_vals - y_min) / span * PLOT_PX
    px_noisy = px + rng.normal(scale=pixel_err, size=px.shape)
    return y_min + px_noisy / PLOT_PX * span


print(f"plot area {PLOT_PX:.0f} px tall; values read to a given pixel precision\n")
print(f"{'axis':<26}{'px err':>8}{'value':>10}{'diff (med)':>13}"
      f"{'ratio':>10}{'which is taller':>18}")
print(f"{'':<26}{'':>8}{'rel err':>10}{'rel err':>13}{'rel err':>10}{'accuracy':>18}")
print("-" * 85)

rows = {}
for label, y_min, y_max in (("0 to 100 (zero-based)", 0.0, 100.0),
                            ("80 to 100 (truncated)", 80.0, 100.0)):
    for pixel_err in (1.0, 3.0):
        a = rng.uniform(y_min + 0.15 * (y_max - y_min),
                        y_max - 0.05 * (y_max - y_min), size=N)
        # The second bar is CLOSE to the first -- the case the question is
        # usually about, and the case where a difference is ill-conditioned.
        b = a + rng.normal(scale=0.04 * (y_max - y_min), size=N)
        b = np.clip(b, y_min + 0.05 * (y_max - y_min), y_max)

        ra = read_values(y_min, y_max, a, pixel_err)
        rb = read_values(y_min, y_max, b, pixel_err)

        v_err = float(np.mean(np.abs(ra - a) / np.abs(a)))
        d_true, d_read = a - b, ra - rb
        keep = np.abs(d_true) > 1e-9
        # MEDIAN, not mean: the relative error of a difference has a heavy
        # tail because |d_true| can be arbitrarily close to zero, and a mean
        # over that is dominated by a handful of near-ties.
        d_err = float(np.median(np.abs(d_read[keep] - d_true[keep])
                                / np.abs(d_true[keep])))
        r_err = float(np.mean(np.abs((ra / rb) - (a / b)) / np.abs(a / b)))
        cmp_ok = float(np.mean(np.sign(d_read) == np.sign(d_true)))

        rows[(label, pixel_err)] = (v_err, d_err, r_err, cmp_ok)
        print(f"{label:<26}{pixel_err:>8.0f}{v_err:>10.4f}{d_err:>13.3f}"
              f"{r_err:>10.4f}{cmp_ok:>18.3f}")

z1 = rows[("0 to 100 (zero-based)", 1.0)]
z3 = rows[("0 to 100 (zero-based)", 3.0)]
t1 = rows[("80 to 100 (truncated)", 1.0)]
print(f"""
Read the value column first, because it is the reassuring one. A one-pixel
reading error on a 400-pixel plot gives a relative error on a single value of
{z1[0]:.4f} -- half of one per cent. If the question is "roughly how big is the
third bar", perception is not the problem, and this is why a model looks
competent when asked to describe a chart.

Now the difference column, which is the same measurement asked a different
question. The median relative error jumps to {z1[1]:.3f} -- a factor of
{z1[1]/z1[0]:.0f} -- for one reason. The two bars are close, so the true
difference is small, and eq:derived-quantity-amplification says the relative
error of a difference is the absolute error divided by that small number. The
errors also do not cancel: two independent readings contribute independent errors
to their difference.

(Median rather than mean, deliberately. The relative error of a difference has a
heavy tail because the denominator can be arbitrarily close to zero, so a mean
over it is a statement about a handful of near-ties rather than about typical
behaviour.)

This is the most useful single fact about chart question answering. "What is the
value of X" is a well-conditioned question and "how much bigger is X than Y" is
an ill-conditioned one -- on the SAME chart, from the SAME reading. The model has
not become worse at perception between the two; the question has become worse at
tolerating perception error.

The ratio column is the control that confirms the diagnosis. A ratio of two close
values has a denominator that is NOT small -- it is one of the bar heights -- so
it stays well-conditioned at {z1[2]:.4f}, right alongside the single-value error.
Differences are ill-conditioned and ratios are not, which is a property of the
arithmetic rather than of the chart.

The last column turns this into something a user meets. At one pixel of error the
comparison "which bar is taller" is right {z1[3]:.3f} of the time; at three
pixels, {z3[3]:.3f}. Not disasters -- and not the near-certainty that the
confident phrasing of the answer will imply. A chart reader states which of two
close bars is larger in the same tone it uses for everything else.

Finally, compare the two axis blocks, where there is a genuine surprise and a
non-surprise. The surprise: a truncated axis makes the chart MORE precise to
read, {t1[0]:.4f} against {z1[0]:.4f}, a factor of {z1[0]/t1[0]:.0f}, because the
same pixels now span a smaller value range so each pixel is worth less. The
non-surprise: the comparison column is IDENTICAL across the two axes, because the
sign of a difference depends only on which bar is taller in pixels, and
truncation does not change pixel geometry (eq:comparison-accuracy).

So axis truncation helps a model reading pixels and misleads a human reading
impressions, simultaneously. Those are different consumers and the chart cannot
serve both.

The engineering conclusion is to stop asking the model to be a measuring
instrument. Where the underlying data exists -- a table, a CSV, the series behind
the plot -- retrieve it and compute the answer (ch:rag-structured). Where it does
not, prefer chart-to-table extraction over direct question answering, so the
reading step happens ONCE and is inspectable, instead of happening invisibly
inside every arithmetic question.""")
```

## 9. Practical Example

**Flattening destroys forms, and by exactly half.** On a one-column form, 1D reading order scores
**1.000**. But it is right for the wrong reason: the value just happens to be the next token. On
the two-column layout most real forms use, it scores **0.500**, while 2D coordinates score
**1.000**.

**The 0.500 is the mechanism, not noise.** Both columns share baselines, so the sequence is
`label_A, label_B, value_A, value_B`. The next value after `label_A` is correct. The next value
after `label_B` belongs to the other column. That is {{eq:two-column-half}}, and it is why the
4-pair and 10-pair rows are identical.

> **IMPORTANT:** This is not an OCR failure: every token was read correctly. It is not a model
> failure: no model ran. It is a **representation failure during flattening**. Because
> {{eq:reading-order-loses-2d}} is non-injective, nothing later in the system can undo it. **A
> pipeline that scores well on paragraphs and badly on forms is usually not worse at forms. It is
> using a representation that threw away what forms are made of.**

**Charts: the measurement is fine and the arithmetic is not.** Reading one pixel off gives a
relative error of **0.0046** on a single value. That is about half a per cent, which is why models
look competent when they describe charts.

**The same reading gives 0.089 on a difference of two close bars.** That is a factor of **19**
worse. {{eq:derived-quantity-amplification}} predicted 0.088, and {{eq:amplification-factor}}
predicted a factor of 21.

**The ratio column confirms the diagnosis, rather than just illustrating it.** A ratio of the same
two values stays at **0.0066**, right beside the single-value error. That is exactly $\sqrt2$
times it, as {{eq:ratio-conditioning}} says. **Differences are ill-conditioned; ratios are not.**
That comes from the arithmetic, not from the chart or the model.

**Now the form the user actually sees.** "Which bar is taller?" is answered right **0.972** of the
time at one pixel of error, and **0.918** of the time at three. Those are not disasters. But they
are not the near-certainty the confident wording of the answer suggests either. About one answer in
twelve is wrong at three pixels. {{eq:trustworthy-comparison}} gives the rule: **the bars must
differ by 0.8% of the axis range for a comparison you can trust 99% of the time** at one pixel, and
by 2.5% at three.

**The axis-truncation result has one surprise and one non-surprise.** Cutting the axis from 0–100
to 80–100 makes the chart **ten times more precise to read** (0.0004 against 0.0046), because the
same pixels cover a smaller range. And comparison accuracy is **identical** on both axes, 0.972 and
0.972. That is because {{eq:comparison-accuracy}} depends only on pixel geometry, and truncation
does not change that.

**So a truncated axis helps a model reading pixels and misleads a human reading impressions, at
the same time.** Different readers; the chart cannot serve both.

## 10. Production Considerations

**Keep bounding boxes all the way through the pipeline.** Once the page is flattened, the geometry
is gone ({{eq:reading-order-loses-2d}}), and no later stage gets it back.

**Use a layout-aware encoder for forms, or a VLM.** Do not use a model that sees only flattened
text and then try to tune it into working.

**Check tables with arithmetic.** {{eq:table-misalignment-silent}} means a misaligned table looks
correct. Check that columns which should add up, do add up.

**Compute {{eq:table-row-accuracy}} for your number of columns.** A 12-column table needs 0.999
accuracy per cell to get 99% of rows right. That is usually the number that justifies a human
review step.

**Never ask a model to compute a difference from a chart.** Extract the series first (option 2 in
{{sec:7-internal-mechanics}}). Then do arithmetic on the numbers.

**Get the underlying data when it exists.** {{ch:rag-structured}} explains how. A chart is a
drawing of a table, and that table probably still exists somewhere.

**Flag close comparisons.** {{eq:trustworthy-comparison}} gives the threshold. Below it, the
answer should be stated with a warning rather than as a fact.

**Record the resolution each page was read at.** {{ch:mm-vit}}'s {{eq:patch-compression}} decides
whether the small text in a table was ever readable.

## 11. Common Mistakes

**Flattening a form and then blaming the model.**

**Treating table extraction as solved because it works on tables with printed lines.**

**Trusting a table that was nearly recovered.** See {{eq:table-misalignment-silent}}.

**Asking a VLM for differences and percentages read off a chart.**

**Assuming a truncated axis is bad for machines.** It is better for machines, and worse for
humans.

**Reporting chart question-answering accuracy as one number** across value, comparison and
arithmetic questions. These have very different conditioning.

**Throwing away the coordinates once a VLM handles layout on its own.** You lose the ability to
check anything.

## 12. Failure Modes

**Key–value mismatch.** Symptom: each extracted field is correct on its own, but attached to the
wrong label. Cause: {{eq:reading-order-loses-2d}}. Detect it by auditing the links between labels
and values, not the values themselves.

**Silent table misalignment.** Symptom: a well-formed table with values under the wrong headers.
Cause: {{eq:table-misalignment-silent}}. Detect it with arithmetic.

**Confident wrong comparison.** Symptom: "A is larger than B" said firmly about bars that are
nearly equal. Cause: {{eq:comparison-accuracy}} is close to its coin-flip region.

**Difference arithmetic garbage.** Symptom: percentage changes and gaps that are wildly wrong while
the values underneath look believable. Cause: {{eq:derived-quantity-amplification}}.

**Merged-cell corruption.** Symptom: from a merged header onward, one row slips over by a column,
and every row after it inherits the slip.

**Header misidentification.** Symptom: the first row of data is treated as a header, so every
value gets labelled by another value.

**Small-table erasure.** Symptom: dense tables are missing entirely. Cause: resolution, early in
the pipeline ({{ch:mm-ocr}}).

## 13. Alternatives

| Approach | Trades away | When it wins |
|---|---|---|
| linearised text + LLM | all geometry | flowing prose only |
| layout-aware encoder ({{cite:huang2022layoutlmv3}}) | needs OCR + boxes | forms and receipts |
| OCR-free structured output ({{cite:kim2022donut}}) | the intermediate | fixed schema, known target |
| general VLM ({{cite:wang2024qwen2vl}}) | inspectability, cost | varied questions, complex layout |
| chart-to-table then compute | one extra step | any chart arithmetic — should be the default |
| retrieve the source data ({{cite:li2023bird}}) | needs the data to exist | always preferable when possible |

**The last two rows are this chapter's practical advice.** Both are under-used, because reading the
picture feels more impressive than looking up the number.

## 14. Evaluation

**Evaluate the label–value links separately from value extraction.** They fail for different
reasons, and a single combined score hides link failures completely.

**Evaluate tables per cell and per row** ({{eq:table-row-accuracy}}), and report both. Per-cell
accuracy can look fine when per-row accuracy is not.

**Break chart question answering down by question type:** value lookup, comparison, difference,
ratio and trend. Their conditioning differs by an order of magnitude (a factor of about ten), so a
single number tells you very little.

**Report the axis range and the plot resolution** in chart evaluations, since
{{eq:chart-value-error}} depends on both.

**Include tables without lines, merged cells and multi-row headers** at the rate they really
occur. Benchmarks contain too many clean tables.

**Audit the links by sampling them**, not by checking that values look believable. Values attached
to the wrong label look believable by their very nature.

## 15. Advanced Concepts

**2D position as a first-class kind of input.** {{maturity:MATURE}} {{eq:2d-position-embedding}}
is the same move as {{ch:mm-vit}}'s patch positions. The general principle is: **any structure
carried by geometry must be given to the model as input**, because flattening cannot be reversed.

**Table structure as graph prediction.** {{maturity:EMERGING}} Here the model predicts which cells
are neighbours: which share a row, and which share a column. This is sturdier than predicting a
grid. When a merged cell appears, it degrades a little in one place, instead of shifting every row
after it.

**Chart derendering.** {{maturity:EMERGING}} This means recovering the original data series from a
plot. It turns {{eq:derived-quantity-amplification}} into a single error you can inspect, instead of
an invisible error inside every question. It is the right default, and still not the common one.

**Conditioning as a general lens.** {{maturity:ESTABLISHED}} {{eq:derived-quantity-amplification}}
is basic numerical analysis (the study of how errors behave in calculations) applied to a system
that sees. The lesson carries over widely: **when a model's output feeds into arithmetic, ask what
the arithmetic does to the error before you blame the model.** Differences of close numbers are the
classic ill-conditioned case, and they are everywhere in analytics questions.

**Documents as the frontier for VLMs.** {{maturity:EMERGING}} {{cite:mathew2021docvqa}} found the
hard questions are about structure. {{cite:masry2022chartqa}} found the hard ones are arithmetic on
values the model has seen. In both cases the *language* half is easy. The errors live where seeing
meets reasoning.

## 16. Connection to Previous Chapters

This chapter makes {{ch:rag-ingestion}}'s {{eq:naive-reading-order}} and
{{eq:table-recoverability}} precise, and measures them. {{ch:mm-ocr}}'s
{{eq:field-error-amplification}} comes back as {{eq:table-row-accuracy}}, with columns in place of
characters. Its argument about silent numeric errors comes back as
{{eq:table-misalignment-silent}}, one level higher in the structure. {{ch:mm-vit}}'s
{{eq:patch-embedding}} is {{eq:2d-position-embedding}} on a fixed grid instead of continuous
coordinates, and its {{eq:patch-compression}} decides whether text can be read.
{{ch:rag-structured}}'s argument (query the data, rather than embedding a picture of it) is the
right answer to most chart questions. Looking ahead: {{ch:mm-vlms}} is where handling layout
happens inside the model, with the consequences for artefacts that this chapter names.

## 17. Exercises

1. Prove {{eq:two-column-half}}. State the property of the layout that makes the accuracy exactly
   one half.
2. In `two-dimensional-position`, add a three-column form. Does 1D accuracy fall to 1/3?
3. Change the same listing so each value sits to the RIGHT of its label in a two-column layout.
   Does 1D reading recover? Why?
4. Derive {{eq:derived-quantity-amplification}} and {{eq:ratio-conditioning}}. Explain where the
   $\sqrt2$ comes from in each.
5. Check {{eq:amplification-factor}}'s predicted 21 against the measured 19. Explain the gap.
6. In `chart-value-amplification`, make the two bars differ by 20% instead of 4%. How does the
   difference error change? Does it match {{eq:amplification-factor}}?
7. Use {{eq:trustworthy-comparison}} to compute the smallest bar gap for 95% reliability at 2
   pixels of error.
8. Take a table extractor you use. Compute per-cell and per-row accuracy on twenty tables. Check
   {{eq:table-row-accuracy}} against what you measure.

## 18. Interview Questions

1. Why does flattening a form into text lose information that cannot be recovered?
2. What exactly does a layout-aware encoder add?
3. Why is recovering a table's structure harder than detecting the table?
4. Why is a nearly-correct table worse than a failed one?
5. A chart model gives good values and bad differences. Explain why.
6. Why is a ratio better conditioned than a difference?
7. Does a truncated axis help or hurt a model reading a chart?
8. When should you extract a chart into a table rather than answer directly?
9. Your form extractor has 98% field accuracy, and users complain about wrong values. What do you
   check?
10. How would you validate an extracted table?

## 19. Research Questions

1. {{eq:reading-order-loses-2d}} is non-injective. Is there a way of flattening that *is*
   injective for the layouts that really occur? How many extra tokens would it cost?
2. {{eq:comparison-accuracy}} assumes independent reading errors. Are a VLM's errors on two bars in
   the same chart correlated? Does that help or hurt?
3. Treating table structure as a graph degrades more gently than treating it as a grid. Is there a
   way to set up the problem so merged cells are a normal case, not an exception?
4. Chart derendering makes the reading error visible. Can a model output a calibrated
   *uncertainty* for each value it reads, so later arithmetic can carry that uncertainty forward?
5. General VLMs handle layout on their own and leave no artefact. Can a VLM be trained to output
   grounded coordinates as a side product, so you can check its work again without a separate
   pipeline?

## 20. Chapter Summary

{{ch:mm-ocr}} got the characters out. This chapter is about the meaning carried by **where they
were**.

**Flattening destroys a form, in a way you can measure exactly.** On the two-column layout most
forms use, matching labels to values from reading order scores **0.500**, against **1.000** from 2D
coordinates. The half comes from the structure ({{eq:two-column-half}}), and it is identical at 4
fields and at 10. The sequence is `label_A, label_B, value_A, value_B`, so half the pairs match
correctly by luck.

**And it is a representation failure, not an OCR or model failure.** Every token was read
correctly, and no model ran. {{eq:reading-order-loses-2d}} is non-injective, so nothing later can
recover what flattening removed. That is why layout-aware encoding ({{eq:2d-position-embedding}})
makes geometry an *input* rather than a rule of thumb applied afterwards.

**Tables are the same argument one level up.** A cell's meaning depends on two other tokens found
by geometry ({{eq:table-cell-addressing}}). So a misalignment does not damage a value. It gives it
the wrong label, producing a well-formed row with the wrong numbers
({{eq:table-misalignment-silent}}). And {{eq:table-row-accuracy}} compounds column by column, so a
12-column table needs 0.999 accuracy per cell to get 99% of rows right.

**Charts multiply perception by arithmetic, and only some questions suffer.** Reading one pixel off
gives a relative error of **0.0046** on a value and **0.0066** on a ratio. But it gives **0.089** on
a difference of two close bars. That is a factor of **19**, which {{eq:amplification-factor}}
predicts at 21. **Differences are ill-conditioned and ratios are not.** That is a fact about the
arithmetic, not the model. Comparison accuracy is **0.972** at one pixel and **0.918** at three.
{{eq:trustworthy-comparison}} says the bars must differ by 0.8% of the axis range for an answer you
can trust 99% of the time.

**Axis truncation contains both a surprise and a non-surprise.** It makes a chart **ten times more
precise to read** (0.0004 against 0.0046), and it leaves comparison accuracy **identical**, because
{{eq:comparison-accuracy}} depends only on pixel geometry. **It helps a model and misleads a human
at the same time.**

The practical conclusion has the same shape in both halves of the chapter: **stop asking the model
to be a measuring instrument.** Get the underlying data where it exists ({{ch:rag-structured}}).
Where it does not, extract the chart into a table, so the reading error happens once and where you
can see it. And keep coordinates all the way through the pipeline, so you can check the structure
at all.

## 21. Further Reading

{{cite:huang2022layoutlmv3}} for making 2D position an input. Its real contribution is the
representation, not the pretraining task.
{{cite:masry2022chartqa}} for reasoning about charts. Read its sorting of question types rather
than the headline accuracy: the types have very different conditioning.
{{cite:mathew2021docvqa}} for the finding that the hard questions about documents are about
structure.
{{cite:kim2022donut}} and {{cite:wang2024qwen2vl}} for the two routes that skip OCR, and
{{ch:mm-ocr}} for what each one gives up.
{{cite:li2023bird}} for the alternative this chapter keeps recommending: if the data exists as
data, query it, rather than reading a picture of it.
