---
id: mm-vlms
number: 126
part: XIII
tier: full
status: draft
requires: [mm-vit, mm-clip, mm-ocr, mm-layout, llm-long-context,
           llm-function-calling, fm-instruction-tuning]
provides: [frozen-tower-connector, visual-token-budget, connector-capacity,
           dynamic-resolution, visual-instruction-tuning, vlm-failure-surface]
citations: [alayrac2022flamingo, li2023blip2, liu2023llava, wang2024qwen2vl,
            radford2021clip, mathew2021docvqa, masry2022chartqa]
---

## 1. Learning Objectives

A *VLM* (vision-language model) is a model that takes images and text in and writes text out. By
the end of this chapter you will be able to:

- Describe the **frozen-tower plus connector** design that every VLM shares, and say what each
  part contributes. (A *frozen* part is one whose weights are not changed during training. The
  *connector* is the small bridge between the image model and the language model.)
- Derive the **visual token budget**: how many image tokens to give the language model. You will
  see it as the product of two factors. One, *legibility*, rises with more tokens. The other,
  *attention*, falls. You will show that the best point *moves with the content*, which is the
  argument for dynamic resolution.
- Measure a connector's **capacity ceiling** (the most information it can pass through). You will
  explain why it acts as a steady tax on every image rather than a cliff you fall off.
- Explain why a connector with a fixed number of queries was right for captioning and wrong for
  documents, even though nothing about it changed.
- Find where a VLM failure comes from: the vision tower, the connector, or the language model.

## 2. Why This Matters

A vision-language model is the tool a reader in 2026 will actually reach for. It rolls everything
from {{ch:mm-classification}} through {{ch:mm-layout}} into a single call. And it works well enough
that the chapters before it can start to look like history.

**They are not history, because a VLM inherits their failures.** It cannot read small print
because of {{ch:mm-vit}}'s {{eq:patch-compression}}. It miscounts things and gets positions wrong
because of how {{ch:mm-clip}} was trained on captions. It gets differences on charts wrong because
of {{ch:mm-layout}}'s {{eq:derived-quantity-amplification}}. Each of those is a failure of one
part, wearing the friendly face of a general model.

This chapter adds the two failures that belong to the VLM itself. Both are budget problems.

**The visual token budget has a best point in the middle, and that point moves.**
{{sec:9-practical-example}} finds it at **N = 256** tokens for a photograph and **N =
1024** for a dense page of text. The reason: legibility (how much fine detail survives) rises as
you add tokens, while the chance that the model actually *uses* any given token falls. That chance
drops from **0.779 at 256 tokens to 0.180 at 4096**, from about four in five to fewer than one in
five. So a fixed grid is the wrong size for most of its inputs, either too big or too small.

**And the connector always loses information, not just eventually.** The measurement corrected the
idea this chapter was first built around. The expectation was that an 8-token connector would
hold up until the image got busy, and then collapse. It does not. At just **four facts**, where
eight tokens ought to be plenty, it already recovers only **0.213** against full projection's
**0.778**. (*Full projection* means passing every image patch through, one token each.)

**A fixed-length connector does not fail at a threshold. It throws information away from the
start, and you only notice when a task needs what was thrown away.** That is exactly why the same
connector looked excellent at captioning and poor at documents, without changing at all.

{{maturity:ESTABLISHED}} The frozen-tower design. {{maturity:MATURE}} Dynamic resolution
({{cite:wang2024qwen2vl}}).

## 3. Prerequisites

This chapter builds on several earlier ones.

- {{ch:mm-vit}} for the vision tower and {{eq:patch-compression}}.
- {{ch:mm-clip}} for how the tower was trained, and what that training did not reward.
- {{ch:llm-long-context}} for why more context does not mean more *usable* context.
- {{ch:llm-function-calling}} for {{eq:max-distractor}}.
- {{ch:fm-instruction-tuning}} for the training stage that makes a VLM follow instructions.
- {{ch:mm-ocr}} and {{ch:mm-layout}} for the document failures a VLM inherits.

## 4. Intuitive Explanation

### Everyone builds the same three pieces

```text
   image --> [ VISION TOWER ] --> [ CONNECTOR ] --> [ LANGUAGE MODEL ] --> text
              usually frozen       the only        usually frozen
              CLIP/SigLIP          new part        (or lightly tuned)
```

{{cite:alayrac2022flamingo}} set the shape. Take two strong pretrained models, freeze them both,
and train only the bridge between them. Every VLM since then is a variation on two questions:
**what the bridge is**, and **how many tokens it outputs**.

The money is the point. Both big models cost huge sums to pretrain, and both already exist. The
connector is small, so a VLM is affordable to build. {{cite:liu2023llava}} pushed this as far as
it goes. They showed that a **single linear projection** (one simple matrix multiplication) plus
good instruction data competes with far more elaborate bridges.

**That moves where the expensive part is.** If the design is just a linear layer, then what sets
one VLM apart from another is the *data*. So {{cite:liu2023llava}}'s contribution is as much its
recipe for making synthetic instruction data as the model itself. It is like two cafés with the
same coffee machine: what makes one better is the beans.

### The token budget pulls both ways

An image becomes $N$ visual tokens inside the language model's context (the text window the model
reads). Two forces pull against each other:

> **More tokens → smaller patches → finer detail survives.** This is {{ch:mm-vit}}'s
> {{eq:patch-compression}}: if a patch is bigger than a pen stroke, the text is gone before the
> model even runs.
>
> **More tokens → the useful token is a smaller share of a longer context.**
> {{ch:llm-long-context}} measured that the context a model can really use is well below what is
> advertised. And {{eq:max-distractor}} says the model gets worse at picking the right item as
> distractors pile up.

Legible is not the same as used. Multiply a rising factor by a falling one and the result peaks
somewhere in the middle. {{sec:9-practical-example}} finds that peak in **different places for
different content**: 256 tokens for a photograph, 1024 for a dense page.

**A photograph at 4096 tokens pays the full attention penalty and gains nothing**, because it was
already fully legible at 256. **A page at 256 tokens was never properly encoded**, and no language
model, however good, can get the lost text back.

That is the case for **dynamic resolution**: let the number of tokens follow the image, rather
than the design. Notice what it does *not* do. It does not raise the ceiling for any one image. It
stops the model paying the same fixed price no matter what it is looking at. Think of buying a
bus ticket priced by distance instead of one flat fare: short trips get cheaper, but no trip gets
faster.

### The connector is a bottleneck with a fixed size

There are three designs. The difference between them is how many tokens come out:

| Connector | Tokens | Character |
|---|---|---|
| linear projection ({{cite:liu2023llava}}) | one per patch | no ceiling; pays full context |
| fixed queries ({{cite:li2023blip2}}) | a constant | cheap; ceiling independent of content |
| pooling | patches / $k$ | middle, same shape of limit |

(*Pooling* means averaging neighbouring patches together to make fewer tokens. *Fixed queries*
means a set number of learned "questions" that each pull out one summary token.)

{{sec:9-practical-example}} measures what a fixed size costs. The result is sharper than the
usual way of putting it. **It is not that eight tokens are fine until the image gets busy.** At
four facts, eight tokens already recover only 0.213, against full projection's 0.778. That is a
steady tax, set by the compression ratio, and it is there even in the simplest image.

**This explains a piece of history that otherwise looks like a step backwards.**
{{cite:li2023blip2}}'s Q-Former (its fixed-query connector) was efficient and correct for
captioning. A caption carries only a handful of facts, and eight tokens can hold them. Point the
same connector at a document, with hundreds of separate facts on a page, and the information was
never there to begin with. The connector did not get worse. The task started needing what it had
always been throwing away. It is like a suitcase that was always small: fine for a weekend, not
for a month, and the suitcase never changed.

### Where a VLM's failures actually come from

Here is a useful habit. When a VLM gets something wrong, ask *which part* caused it.

| Symptom | Component | Chapter |
|---|---|---|
| cannot read small text | tower — patch compression | {{ch:mm-vit}} |
| miscounts objects | tower supervision — captions rarely count | {{ch:mm-clip}} |
| confuses spatial relations | tower supervision, same reason | {{ch:mm-clip}} |
| loses detail in complex images | connector capacity | this chapter |
| ignores part of a long document | token budget / attention | {{ch:llm-long-context}} |
| chart differences wrong | arithmetic conditioning | {{ch:mm-layout}} |
| fluent, confident, fabricated | language model | {{ch:llm-hallucination}} |

**Most of the right-hand column is not this chapter.** That is the argument for having read the
others.

## 5. Formal Explanation

### 5.1 The architecture

$$ y = \text{LM}\big(\,[\,c(f_V(x)),\; \text{prompt tokens}\,]\,\big), \qquad c: \mathbb{R}^{P \times d_V} \to \mathbb{R}^{T \times d_L} $$ (eq:vlm-architecture)

Here $f_V$ is the frozen vision tower. It produces $P$ patch features (one summary vector per
patch). And $c$ is the connector, which outputs $T$ tokens in the language model's *embedding
space* (the space of number-lists the language model uses to represent words). **Only $c$
must be trained.** And $T$ is the design choice that everything else follows from.

### 5.2 The token budget

There are two factors. The first is legibility. A feature of size $s$ pixels survives when the
patch is no bigger than it, and the patch size is $\text{img}/\sqrt{N}$:

$$ \ell(N) = \min\!\left(1,\; \frac{s\sqrt{N}}{\kappa\,\text{img}}\right) \quad \text{— increasing in } N $$ (eq:legibility)

In plain words: more tokens means smaller patches, so smaller details survive, up to the point
where everything is readable.

The second is attention. From {{eq:max-distractor}}, the chance that the model uses a given useful
token falls as the context fills up:

$$ a(N) = \frac{1}{1 + N/N_0} \quad \text{— decreasing in } N $$ (eq:attention-dilution)

$$ \text{utility}(N) = \ell(N)\, a(N) $$ (eq:legible-times-attended)

$\ell$ levels off at 1 once the patches are smaller than the feature, but $a$ keeps falling. So
**the best point is at, or just past, the point where $\ell$ levels off**. And that point depends
on $s$, which is a property of the *image*:

$$ N^{*} \approx \left(\frac{\kappa\,\text{img}}{s}\right)^{2} $$ (eq:optimal-token-count)

**{{eq:optimal-token-count}} is the whole argument for dynamic resolution.**
$N^*$ grows as $1/s^2$. So content with details four times finer wants sixteen times as many
tokens, and no single fixed grid can serve both.

### 5.3 The cost

$$ C(N) = \underbrace{\alpha N}_{\text{prefill}} + \underbrace{\beta N^2}_{\text{attention}} $$ (eq:vlm-cost)

The first part is *prefill*: reading the tokens in, which costs in proportion to their number. The
second is attention, where every token looks at every other, so the cost grows with the square.
This is {{ch:mm-vit}}'s {{eq:vit-attention-cost}}, now showing up in the language model's context
instead of the tower's. Combine it with {{eq:optimal-token-count}} and the cost grows as
$s^{-2}$ to $s^{-4}$ in feature size. **Halving the size of the text you need to read multiplies
the cost by between 4 and 16.**

### 5.4 Connector capacity

The connector maps $P$ patch vectors to $T$ tokens. Whatever form it takes, its output holds at
most $T \cdot d_L$ numbers, against the input's $P \cdot d_V$. So the compression ratio

$$ \rho_c = \frac{T\,d_L}{P\,d_V} $$ (eq:connector-capacity)

sets a limit on what can get through. There are two consequences, and the measurement proves the
second:

**(a)** Information beyond the limit is lost for good, before the language model sees anything.

**(b)** The loss **does not depend on how much is in the picture**. It applies to the simplest
image too, because $\rho_c$ does not depend on what is in the picture:

$$ \frac{\partial\, \text{loss}}{\partial(\text{content complexity})} \approx 0 \quad \text{at fixed } \rho_c $$ (eq:uniform-tax)

**{{eq:uniform-tax}} is the corrected intuition.** A fixed-length connector always loses
information. The *task* decides whether you notice.

### 5.5 Two ceilings, compounding

There is a second limit. It belongs to the patch representation itself, not the connector. $P$
patches of $d_V$ dimensions can only hold a limited number of overlapping facts, so packing more
into an image hurts *every* design. {{sec:9-practical-example}} measures full projection falling
from 0.778 → 0.669 as the density of facts goes up 256-fold.

The two limits combine unevenly:

$$ \text{relative loss at } T=8: 44\%, \qquad \text{at } T=P: 14\% $$ (eq:compounding-ceilings)

In plain words: as the image gets busier, the 8-token connector loses 44% of what it had, while
full projection loses only 14%. **Compression does not just take off a fixed amount. It makes the
system more fragile to exactly the busy content that made compression tempting in the first
place.**

### 5.6 Instruction tuning

The connector lines up the image and text representations. It does not make the model follow
instructions. {{cite:liu2023llava}}'s second training stage is {{ch:fm-instruction-tuning}}
applied to images and text together. The training data is made by prompting a text-only model with
written descriptions of images.

$$ \text{VLM quality} \approx g(\text{tower},\, \text{LM},\, \underbrace{\text{instruction data}}_{\text{the expensive part}}) $$ (eq:vlm-quality)

Since a linear connector competes with elaborate ones, the third input of {{eq:vlm-quality}}, the
instruction data, is where the real difference between models lies.

## 6. Mathematical Foundation

### 6.1 The optimum, worked

At $\text{img} = 1024$ px, $\kappa = 0.9$:

| content | feature $s$ | $N^*$ from {{eq:optimal-token-count}} | measured |
|---|---|---|---|
| photograph | 90 px | $(0.9\cdot1024/90)^2 = 105$ | **256** |
| slide | 26 px | $(0.9\cdot1024/26)^2 = 1257$ | **1024** |
| dense page | 11 px | $(0.9\cdot1024/11)^2 = 7022$ | **1024** |

For the photograph and the slide, the formula matches the measurement to within one step of the
grid that was tested. **The dense page does not match**, and the mismatch tells you something.
{{eq:optimal-token-count}} ignores $a(N)$. For very fine details, the attention penalty bites
before legibility levels off. So the true best point is *below* the value that would make
everything legible. The model settles for partly legible text rather than paying the full
dilution cost.

$$ \text{when } N^*_{\ell} \text{ is large, } N^*_{\text{true}} < N^*_{\ell} \quad \text{— the page is never fully read} $$ (eq:unreachable-legibility)

> **MATH NOTE:** {{eq:unreachable-legibility}} is the honest reason why VLMs are still imperfect on
> dense documents, even at high resolution. It is not that nobody has found the right budget yet.
> It is that, at the budget that would make the page legible, dilution (attention spread too thin)
> has already cost more than legibility gained. The fix is not more tokens. It is a better $a(N)$,
> and that is {{ch:llm-long-context}}'s problem, not a vision problem.

### 6.2 What each factor contributes

Compare $N = 256$ against $N = 4096$:

| content | legible @256 | @4096 | attended @256 | @4096 |
|---|---|---|---|---|
| photograph | **1.000** | 1.000 | 0.779 | **0.180** |
| dense page | **0.191** | 0.764 | 0.779 | **0.180** |

**Read the photograph's row as pure loss.** Legibility is already 1.000 at 256. So the sixteenfold
increase gains nothing and costs a factor of 4.3 in attention. **Read the page's row as a real
trade.** Legibility improves fourfold while attention falls by about the same factor. That is
why the page's best point is in the middle rather than at either end.

### 6.3 The compression tax, quantified

Here is how much can be recovered, measured against the compression ratio $T/P$:

$$ T/P = 0.125 \to 0.213, \qquad 0.5 \to 0.583, \qquad 1.0 \to 0.778 $$ (eq:compression-tax)

Roughly, $R^2 \propto (T/P)^{0.35}$. (R², the share of the information you can recover, grows with
the compression ratio raised to the power 0.35.) **This is sub-linear, so the first tokens you
remove are the cheapest, and the last ones are not.** Halving from full projection to $T = P/2$
costs a quarter of the recoverable information. Going down to $T = P/8$ costs three quarters.

And the pooling control confirms the *mechanism*. Learned global queries and simple averaging of
neighbours reach **0.213** and **0.232** at the same $T$. **Two completely different ways of
compressing give almost the same result.** So the limit is set by the number of tokens. The method
changes the constant, not the shape of the curve.

## 7. Internal Mechanics

```mermaid {#fig:vlm-stack caption="The shared architecture, with the two budgets marked. T is the connector's output size and sets eq:connector-capacity's ceiling; it is also what lands in the language model's context, so it drives eq:legible-times-attended's dilution. One number, two independent costs, which is why it is the design decision."}
flowchart LR
    IMG["image"] --> VT["vision tower<br/>(frozen CLIP/SigLIP)"]
    VT --> PF["P patch features"]
    PF --> CN{"connector"}
    CN -->|"linear: T = P"| TK["T visual tokens"]
    CN -->|"queries: T fixed"| TK
    CN -->|"pooling: T = P/k"| TK
    TK --> CTX["language model context"]
    PR["text prompt"] --> CTX
    CTX --> LM["language model<br/>(frozen or lightly tuned)"]
    LM --> OUT["text"]
    CN -.->|"eq:connector-capacity:<br/>hard information ceiling"| TK
    TK -.->|"eq:attention-dilution:<br/>more tokens, less used"| CTX
```

### 7.1 Dynamic resolution, concretely

{{cite:wang2024qwen2vl}}'s method lets the grid of patches follow the image's real size, instead of
resizing every image to a fixed square. A small image becomes few tokens. A large page becomes
many.

**Two consequences that are easy to miss:**

- The position encoding (how the model knows where each patch sits) must handle grids of different
  sizes. That is why *rotary* schemes over 2D positions, which work out position by rotating the
  vectors, replace learned embeddings for each fixed position ({{ch:mm-vit}}).
- **The cost now depends on the input.** So planning how much work a server can handle needs the
  *distribution* (the spread) of input sizes, not one cost per image. A batch of documents and a
  batch of thumbnails are different workloads on the same endpoint.

### 7.2 Tiling, and its seam

Here is the common way to reach high resolution without one enormous grid. Cut the image into
tiles. Encode each tile at the tower's normal resolution. Then join all the tokens together. Usually
you also add a shrunken thumbnail of the whole image, so the model has the big picture.

**The failure this brings is the seam.** An object, or a table row, that crosses two tiles is not
fully seen by either tile. The model has to rebuild it from two partial views, with no clear signal
that they sit next to each other. The symptom: errors bunch up on content that crosses tile
boundaries. This looks random until you draw the tile grid over the error cases. It is like a
photo split across two pages of a magazine, with the fold running through someone's face.

### 7.3 What is frozen and what is not

| Component | Usually | Why |
|---|---|---|
| vision tower | frozen | pretrained on far more data than you have |
| connector | trained | it is the new part |
| language model | frozen, or LoRA | full fine-tuning degrades text ability |

(*LoRA* is a cheap fine-tuning method that trains only a small add-on to the weights.)

**Unfreezing the tower is tempting, and usually wrong.** The tower's broad abilities came from
{{cite:radford2021clip}}-scale data. Your fine-tuning set is small enough to wreck them. This is
the *catastrophic forgetting* of {{part:14}}, where new training wipes out old skills. And it has
an added cost: the damage shows up on inputs you did not test.

## 8. Implementation

```python {tier=A name=visual-token-budget}
"""The visual token budget, and why one fixed resolution is wrong for everything.

A VLM turns an image into visual tokens and puts them in a language model's
context. How many is the central design decision, and it is pulled in two
directions at once.

More tokens means smaller patches, so finer detail survives the patch embedding
(ch:mm-vit, eq:patch-compression) and more of the page is LEGIBLE. More tokens
also means the relevant token is a smaller share of a longer context, and
ch:llm-long-context measured that usable context is well below advertised
context -- so being legible is not the same as being USED
(eq:legible-times-attended).

The product of a rising factor and a falling one has an interior maximum, and
where it sits depends on how much detail the image actually contains. This listing
finds it, then shows the optimum MOVING with content density -- which is the
argument for dynamic resolution (cite:wang2024qwen2vl).
"""
import numpy as np

IMG_PX = 1024.0            # page rendered at this many pixels on a side
STROKE_RATIO = 0.9         # a feature is legible if patch <= feature / this
ATT_HALF = 900.0           # tokens at which attention to a given token halves
COST_LIN = 1.0             # per-token prefill cost, arbitrary units
COST_QUAD = 1.0 / 1500.0   # attention's quadratic term, relative to the linear


def legible_share(n_tokens, feature_px):
    """eq:legibility -- share of features that survive patchification: a feature
    is resolvable when the patch is no larger than the feature itself."""
    patch = IMG_PX / np.sqrt(n_tokens)
    return float(np.clip(feature_px / (patch * STROKE_RATIO), 0.0, 1.0))


def attended(n_tokens):
    """eq:attention-dilution. ch:llm-long-context and ch:llm-function-calling's
    eq:max-distractor: the chance the model actually uses a given relevant token
    falls as the context fills with others."""
    return 1.0 / (1.0 + n_tokens / ATT_HALF)


def cost(n_tokens):
    """eq:vlm-cost: linear prefill plus quadratic attention."""
    return COST_LIN * n_tokens + COST_QUAD * n_tokens ** 2


CONTENT = [("a photograph (coarse)", 90.0),
           ("a slide (medium text)", 26.0),
           ("a dense page (small print)", 11.0)]
BUDGETS = (64, 256, 576, 1024, 2304, 4096)

print(f"page rendered at {IMG_PX:.0f} px; a feature is legible when the patch "
      f"is no bigger than it\n")
print(f"{'content':<28}" + "".join(f"{'N=' + str(b):>10}" for b in BUDGETS)
      + f"{'best N':>9}{'at cost':>10}")
print("-" * 97)

best = {}
for name, feat in CONTENT:
    scores = [legible_share(b, feat) * attended(b) for b in BUDGETS]
    i = int(np.argmax(scores))
    best[name] = (BUDGETS[i], scores[i], cost(BUDGETS[i]))
    print(f"{name:<28}" + "".join(f"{s:>10.3f}" for s in scores)
          + f"{BUDGETS[i]:>9}{cost(BUDGETS[i]):>10.0f}")

print(f"\n{'content':<28}{'legible@256':>13}{'attended@256':>14}"
      f"{'legible@4096':>14}{'attended@4096':>15}")
print("-" * 84)
for name, feat in CONTENT:
    print(f"{name:<28}{legible_share(256, feat):>13.3f}{attended(256):>14.3f}"
          f"{legible_share(4096, feat):>14.3f}{attended(4096):>15.3f}")

photo, dense = best["a photograph (coarse)"], best["a dense page (small print)"]
print(f"""
Every row has an interior maximum, and the maxima are in different places:
N={photo[0]} for the photograph and N={dense[0]} for the dense page. That is the
whole argument in one line -- there is no single token budget that is right for
both, and a model with a fixed grid is mis-sized for most of its inputs.

The second table shows the two factors separately, which is what makes the shape
non-obvious. At N=256 the photograph is already fully legible (1.000) and the
dense page is not ({legible_share(256, 11.0):.3f}) -- the patch is far larger than
the print, so most of the text never survives the patch embedding
(eq:patch-compression). Going to N=4096 fixes legibility for the dense page,
raising it to {legible_share(4096, 11.0):.3f}.

And it costs something the accuracy-only view misses. Attention to any given
relevant token falls from {attended(256):.3f} to {attended(4096):.3f} across that
same change, because the relevant token is now competing with sixteen times as
many others. For the photograph, which was ALREADY fully legible at 256, that
trade is pure loss: it pays the full attention penalty and buys nothing, which is
why its optimum sits at the small end of the table.

So the two content types want opposite things. Spending 4096 tokens on a
photograph wastes budget and dilutes attention; spending 256 on a dense page means
the text was never encoded and no amount of language modelling recovers it. A
fixed grid has to choose, and it is wrong in one direction or the other for almost
every image.

That is the case for dynamic resolution (cite:wang2024qwen2vl): let the token
count follow the image rather than the architecture, so a photograph gets few
tokens and a page gets many. Note what it is NOT solving -- it does not raise the
ceiling for any single image, it just stops the model paying a fixed price
regardless of what it is looking at. The ceiling is still
eq:legible-times-attended.

The cost column is the reason this cannot simply be solved by always choosing the
largest budget. Cost is linear in tokens plus quadratic in attention
(eq:vlm-cost), so the dense page's optimum costs
{dense[2] / photo[2]:.0f} times the photograph's. A system that sends every image
at document resolution is paying document prices for photographs, at a scale where
that is most of the bill.""")
```

The first listing budgets the tokens. The second asks what the connector does to them along the
way.

```python {tier=A name=connector-capacity}
"""The connector is a bottleneck, and a fixed-length one is a hard ceiling.

Between the vision tower and the language model sits a connector that turns P
patch features into T tokens the LLM will read. The design space is small and the
consequences are not:

  FULL PROJECTION   T = P. Every patch becomes a token (cite:liu2023llava's
                    linear projector). Nothing is discarded and the context bill
                    is the full patch count.
  FIXED QUERIES     T is a constant, independent of the image
                    (cite:li2023blip2's Q-Former). Cheap, and it imposes a
                    capacity ceiling that does not move with content
                    (eq:connector-capacity).
  POOLING           T = P/k. A middle position with the same shape of limit.

The question this listing answers is not "which is more accurate" but "how many
distinct things can an image convey through each", because that is what a fixed T
bounds. Facts are placed in the image, passed through each connector, and then
recovered by a linear decoder -- so what is measured is whether the INFORMATION
survived, not whether some particular model used it.
"""
import numpy as np

rng = np.random.default_rng(97)

P, D = 64, 16          # patches, feature dimension per patch
N_IMG = 3000
NOISE = 0.35


def make_images(n_facts):
    """Each image contains a random subset of n_facts distinct facts. A fact
    lives in one patch and has its own direction."""
    where = rng.integers(0, P, size=n_facts)
    dirs = rng.normal(size=(n_facts, D))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    Y = (rng.random((N_IMG, n_facts)) < 0.5).astype(float)
    X = NOISE * rng.normal(size=(N_IMG, P, D))
    for f in range(n_facts):
        X[:, where[f], :] += Y[:, f:f + 1] * dirs[f]
    return X, Y


def connector(kind, T):
    """Return a (T, P) mixing matrix."""
    if kind == "full":
        return np.eye(P)
    if kind == "pool":
        A = np.zeros((T, P))
        g = P // T
        for t in range(T):
            A[t, t * g:(t + 1) * g] = 1.0 / g
        return A
    # Fixed learned queries, modelled as a dense random mixing over patches --
    # each query reads the whole image and emits one token.
    A = rng.normal(size=(T, P)) / np.sqrt(P)
    return A


def recoverable(X, Y, A):
    """Mean R^2 of a ridge decoder recovering each fact's presence from the
    connector's OUTPUT. This measures information survival, not model skill."""
    Z = np.einsum("tp,npd->ntd", A, X).reshape(len(X), -1)
    Z = np.hstack([Z, np.ones((len(Z), 1))])
    ridge = 1e-3 * np.eye(Z.shape[1])
    W = np.linalg.solve(Z.T @ Z + ridge, Z.T @ Y)
    pred = Z @ W
    ss_res = ((Y - pred) ** 2).sum(0)
    ss_tot = ((Y - Y.mean(0)) ** 2).sum(0)
    return float(np.mean(1.0 - ss_res / ss_tot))


FACTS = (4, 16, 64, 256, 1024)
SETUPS = [("full projection (T=64)", "full", P),
          ("fixed queries, T=8", "query", 8),
          ("fixed queries, T=32", "query", 32),
          ("pooling to T=8", "pool", 8)]

print(f"{P} patches of {D} dims; facts recovered by a linear decoder from the "
      f"connector output\n")
print(f"{'connector':<26}{'tokens':>8}" + "".join(f"{str(m) + ' facts':>12}"
                                                  for m in FACTS))
print("-" * 94)

res = {}
for name, kind, T in SETUPS:
    row = []
    for m in FACTS:
        X, Y = make_images(m)
        row.append(recoverable(X, Y, connector(kind, T)))
    res[name] = row
    print(f"{name:<26}{T:>8}" + "".join(f"{v:>12.3f}" for v in row))

q8, q32 = res["fixed queries, T=8"], res["fixed queries, T=32"]
full, pool8 = res["full projection (T=64)"], res["pooling to T=8"]
print(f"""
The first thing to read is a column, not a row, and it corrects the intuition
this listing was built to test. The expectation was a KNEE -- a fixed-length
connector holding up while the content fits inside T tokens and collapsing once
it does not. There is no knee. At 4 facts, where eight tokens ought to be
plentiful, T=8 already recovers only {q8[0]:.3f} against full projection's
{full[0]:.3f}.

So a fixed-length connector is not "adequate until the image gets busy". It is
LOSSY ALWAYS, by an amount set by the compression ratio T/P, and the loss is
there in the simplest image. The ceiling is a uniform tax rather than a cliff
(eq:uniform-tax).

That distinction changes the diagnosis in a useful way. If it were a cliff you
would expect a connector to work and then fail as documents got denser, and you
would look for the threshold. What actually happens is that the information is
missing from the start and you only NOTICE when a task needs the part that was
discarded. Captioning does not need it -- a caption conveys a handful of facts, so
eight tokens carry enough of them and cite:li2023blip2's efficiency argument was
correct for what it was measured on. Document work needs it, which is where the
same connector looked like it had regressed and had not changed at all.

Read across the rows for the second, separate effect. Content density degrades
every connector -- full projection falls from {full[0]:.3f} to {full[-1]:.3f} as
facts go from 4 to 1024 -- because facts start sharing patches and superpose
within a fixed-dimension feature. That is a SECOND ceiling, belonging to the patch
representation rather than the connector, and it is why more visual tokens
eventually stop helping even with no connector at all.

The two ceilings compound unevenly, which is the practically important part. Over
the same sweep the T=8 connector falls {(1 - q8[-1]/q8[0]) * 100:.0f}% while full
projection falls {(1 - full[-1]/full[0]) * 100:.0f}%. Compression does not merely
subtract a constant; it makes the system more fragile to exactly the density that
makes compression tempting (eq:compounding-ceilings).

The pooling row is the control. It compresses 64 patches to 8 tokens by a
completely different mechanism -- averaging neighbours rather than learned global
queries -- and lands at {pool8[0]:.3f} against the query connector's {q8[0]:.3f}.
Essentially the same. What sets the ceiling is the token count, and how you get
there changes the constant rather than the shape.

So the design question is not which connector is more elegant. It is: how many
distinct things must one image convey, and can I afford that many tokens? A
caption needs few, a spreadsheet needs many, and that number -- not FLOPs and not
architecture -- is what should set T. cite:liu2023llava's plain linear projection
won for documents not because it is cleverer but because it declines to answer
the question in advance.""")
```

## 9. Practical Example

**The best token budget moves with the content.** Every content type has a best point in the
middle, and they sit in different places: **N = 256** for a photograph, **N = 1024** for a dense
page.

The two factors explain the shape. At **N = 256** the photograph is already fully legible
(**1.000**). The dense page is only at **0.191**: the patch is far bigger than the print, so most
of the text does not survive {{eq:patch-compression}}. Going up to **N = 4096** raises the page to
**0.764**. But it drops the attention paid to any one token from **0.779 to 0.180**.

**For the photograph, that trade is pure loss.** It was already fully legible, so the sixteenfold
increase gains nothing and pays the whole dilution penalty. **For the page, it is a real trade**,
which is why its best point is in the middle.

**So a fixed grid is wrong, one way or the other, for almost every image.** That is the argument
for dynamic resolution. {{eq:optimal-token-count}} predicted 105 tokens for the photograph and
1257 for the slide, against measured values of 256 and 1024. Those are within one step of the grid.

> **IMPORTANT:** The dense page is where the formula breaks, and the break tells you something.
> {{eq:optimal-token-count}} says 7022 tokens, but the measured best is 1024. The reason is
> {{eq:unreachable-legibility}}: at the budget that would make the page legible, dilution has
> already cost more than legibility gains. **The page is never fully read, at any budget.** This is
> not a tuning failure. The fix is a better $a(N)$, which is {{ch:llm-long-context}}'s problem, not
> a vision one.

**And the connector always loses information, not just eventually.** This listing was built to
find a *knee* (a point where performance suddenly drops), and there is none. At **four facts**,
where eight tokens should be plenty, T=8 recovers only **0.213**, against full projection's
**0.778**.

**A fixed-length connector does not fail at a threshold. It throws information away from the
start.** That is a more useful diagnosis than a cliff would be. You do not hunt for a density
threshold. You ask whether your task needs what was always missing. Captioning does not: a caption
carries a handful of facts. So {{cite:li2023blip2}}'s efficiency argument was correct for what it
was measured on. Documents do need it. That is why the same connector seemed to get worse while
nothing about it changed.

**The second limit belongs to the patch representation.** Busier content hurts everything: full
projection falls **0.778 → 0.669** as fact density rises 256-fold. And the two limits combine
unevenly. **T=8 loses 44%** over that range, against full projection's **14%**
({{eq:compounding-ceilings}}). **Compression makes the system more fragile to exactly the busy
content that made compression tempting.**

**And the pooling control confirms the mechanism.** Learned global queries and neighbour-averaging
are completely different ways to compress, yet they land at **0.213** and **0.232** at the same
$T$. The limit is the number of tokens. The method changes the constant, not the shape.

## 10. Production Considerations

**Size the token budget to your content, not to a default.** Use {{eq:optimal-token-count}}:
measure the smallest detail you must read, and compute.

**Use dynamic resolution if it is available.** Plan capacity from the *distribution* of input
sizes. A batch of documents and a batch of thumbnails are different workloads on one endpoint.

**Do not send photographs at document resolution.** It is pure cost. Measured: the dense page's
best budget costs ~6× the photograph's.

**Prefer a full-projection connector for document work.** Use a compressed one only where you have
measured that the task needs few facts per image.

**Check for tile seams** if your provider uses tiles. Draw the tile grid over your error cases.
Content crossing boundaries is the telltale sign.

**Keep the vision tower frozen** unless you have a large dataset from your own domain. If you do
unfreeze it, test its general abilities afterwards.

**Pin each failure on a part before you try to fix it** (see the table in
{{sec:4-intuitive-explanation}}). Most VLM complaints are failures of the tower or its training
that no prompt can reach.

**Log the input resolution and token count for every request.** Without them, you cannot tell a
budget failure from a model failure.

## 11. Common Mistakes

**Treating the VLM as a black box**, when most failures can be traced to one part.

**Assuming more visual tokens is always better.** {{eq:legible-times-attended}} says no.

**Using a fixed-query connector for documents.**

**Resizing a document to the tower's default square**, and losing the text before the model even
runs.

**Fine-tuning the vision tower on a small dataset.**

**Trusting chart differences and counts read by a VLM.** {{ch:mm-layout}} and {{ch:mm-clip}} show
those are the two weakest cases.

**Testing on captioning and then using the model on documents.** That is exactly the mistake
{{eq:uniform-tax}} explains.

## 12. Failure Modes

**Small-text blindness.** Symptom: it cannot read fine print, whatever the prompt. Cause: patch
compression in the tower, or the input being shrunk. Nothing later in the system can fix it.

**Detail loss in busy images.** Symptom: correct on simple images, misses things in complex ones.
Cause: {{eq:connector-capacity}} plus {{eq:compounding-ceilings}}.

**Long-document neglect.** Symptom: it pays attention to the first page and ignores later ones.
Cause: {{eq:attention-dilution}}.

**Tile-seam errors.** Symptom: errors on content that crosses tile boundaries.

**Counting and spatial errors.** Symptom: wrong object counts, left and right mixed up. Cause:
{{ch:mm-clip}}'s caption-based training never rewarded getting these right.

**Confident fabrication.** Symptom: fluent detail that is not in the image. Cause: the language
model. It gets worse when the visual evidence was weak, which happens exactly when the budget was
too small.

**Cost blowup on a mixed workload.** Symptom: spending far above the forecast. Cause: dynamic
resolution meeting a stream of large inputs.

## 13. Alternatives

| Alternative | Trades away | When it wins |
|---|---|---|
| specialist model per task | generality | high volume, one task, latency-bound |
| pipeline ({{ch:mm-ocr}}) | implicit layout handling | when you need the text artefact |
| fixed-query connector ({{cite:li2023blip2}}) | capacity | captioning, few facts per image |
| full projection ({{cite:liu2023llava}}) | context budget | documents, dense content |
| tiling | seam errors | high resolution on a fixed-grid tower |
| dynamic resolution ({{cite:wang2024qwen2vl}}) | predictable cost | mixed input sizes |

**The second row is the one people skip most often.** A VLM handles layout on its own, and does it
correctly, but it leaves no artefact behind. {{ch:mm-ocr}}'s {{eq:different-artefacts}} argues that
the text layer is the real product for most document systems. So the answer is usually to use both,
not one or the other.

## 14. Evaluation

**Evaluate at the resolution you will really use**, and report it. A VLM score without its input
resolution cannot be reproduced.

**Break results down by how busy the content is:** captioning, natural images, slides, dense
documents. {{eq:uniform-tax}} says a connector that looks fine on one will not on another.

**Evaluate document tasks on their own** ({{cite:mathew2021docvqa}}), and chart tasks by question
type ({{cite:masry2022chartqa}}). Their failure modes are unrelated.

**Test counting and spatial relations directly.** They are the known weak spots, and general
benchmarks give them too little weight.

**Report cost per image next to accuracy.** With dynamic resolution the two are linked. Comparing
accuracy at different token counts is not a fair comparison.

**In any error analysis, pin each error on a part.**

## 15. Advanced Concepts

**Any resolution as the current frontier.** {{maturity:MATURE}} {{cite:wang2024qwen2vl}}'s dynamic
resolution plus 2D rotary positions is the design most new VLMs use. Its effect on cost (the price
depends on the input) gets much less discussion than its effect on accuracy.

**Token pruning and merging.** {{maturity:EMERGING}} Many visual tokens are redundant: blank
margins, plain backgrounds. Merging them attacks {{eq:attention-dilution}} directly. It keeps
legibility while shortening the context. It is the only change that improves both parts of
{{eq:legible-times-attended}} at the same time.

**Interleaved image-text training.** {{maturity:MATURE}} {{cite:alayrac2022flamingo}} trained on
sequences where images and text alternate. That is what makes reasoning across several images
possible, along with *in-context learning* with images (learning a task from examples in the
prompt). A model trained only on single image-caption pairs will not do it, however you prompt it.

**The connector's ceiling as a design rule.** {{maturity:EMERGING}} You can run
{{eq:connector-capacity}} backwards. Given how many separate facts a task needs from one image, it
tells you how many tokens the connector must output. Almost nobody sizes connectors this way, and
it takes one division.

**Instruction data as what sets models apart.** {{maturity:MATURE}} {{eq:vlm-quality}} with a
linear connector says the design is close to a commodity (something anyone can get), and the data
is not. So the skill to take away from {{cite:liu2023llava}} is the recipe for synthetic data, not
the model.

## 16. Connection to Previous Chapters

{{ch:mm-vit}} is the tower, and {{eq:patch-compression}} is where {{eq:legibility}} comes from.
{{ch:mm-clip}} is how the tower was trained, and why counting and spatial relations are weak.
{{ch:llm-long-context}} and {{ch:llm-function-calling}}'s {{eq:max-distractor}} supply
{{eq:attention-dilution}}. So the visual token budget is really a context-budget problem wearing a
vision hat. {{ch:mm-ocr}}'s {{eq:different-artefacts}} is the argument for keeping a pipeline
running alongside. {{ch:mm-layout}}'s {{eq:derived-quantity-amplification}} explains the chart
failures a VLM inherits. {{ch:fm-instruction-tuning}} is the second training stage. Looking ahead:
{{ch:mm-multimodal-rag}} indexes what this chapter reads, and {{ch:mm-video-audio}} multiplies
{{eq:legible-times-attended}} by the number of frames.

## 17. Exercises

1. Use {{eq:optimal-token-count}} to compute $N^*$ for 8-point text on an A4 page
   rendered at 150 DPI (dots per inch). Compare it with a real VLM's default.
2. Work out the shape of {{eq:legible-times-attended}}. Show that the best point is at or past the
   point where $\ell$ levels off.
3. In `visual-token-budget`, halve `ATT_HALF`. Which best points move, and in which direction?
4. Add a content type with 4 px features. Does {{eq:unreachable-legibility}} apply? What does the
   table show?
5. In `connector-capacity`, sweep $T$ from 4 to 64 at 64 facts. Fit the exponent in
   {{eq:compression-tax}}.
6. Change the same listing so the facts are bunched together in space rather than spread evenly.
   Does pooling now beat learned queries?
7. Use {{eq:connector-capacity}} to size a connector for a task that needs 200 separate facts per
   image. What $T$ do you need, and what does it cost by {{eq:vlm-cost}}?
8. Take a VLM you use. Find its default token count per image and how it tiles images. Then build
   an input that sits across a tile boundary. Measure its error rate against a centred version.

## 18. Interview Questions

1. Draw a VLM's design and say which parts are trained.
2. Why are more visual tokens not always better?
3. Where does the best visual token budget come from, and what moves it?
4. What is a connector's capacity ceiling? Is it a cliff or a tax?
5. Why did fixed-query connectors lose ground to linear projections?
6. Why can a VLM not read small print, and what would fix it?
7. What problem does dynamic resolution solve, and what problem does it not solve?
8. Your VLM is right on simple images and wrong on busy ones. What is going on?
9. Would you fine-tune the vision tower? Explain why or why not.
10. When would you use an OCR pipeline instead of a VLM, or alongside one?

## 19. Research Questions

1. {{eq:unreachable-legibility}} says dense pages are never fully read, because dilution grows
   faster than legibility. Does token merging change that conclusion, or only the constant?
2. The sub-linear exponent in {{eq:compression-tax}} was measured on random mixings. Does a
   *learned* connector get a better exponent? By how much?
3. {{eq:compounding-ceilings}} shows that compression makes the system more sensitive to busy
   content. Is there a connector whose loss adapts to the content rather than being fixed?
4. Tiling creates seams. Is there an overlap or position-encoding scheme that provably removes the
   penalty at tile boundaries?
5. {{eq:vlm-quality}} makes instruction data what sets models apart. What is the scaling law for
   multimodal instruction data (how quality grows with more of it), and does it level off?

## 20. Chapter Summary

Every VLM is built from the same three pieces: a **frozen vision tower, a trained connector, and a
frozen language model** ({{eq:vlm-architecture}}). {{cite:liu2023llava}} showed the connector can
be a single linear layer. That moves what sets models apart from the design to the **instruction
data** ({{eq:vlm-quality}}).

**The visual token budget has a best point in the middle, and it moves with the content.**
Legibility rises with more tokens ({{eq:legibility}}), and the attention paid to any one token
falls ({{eq:attention-dilution}}). So their product peaks in the middle: measured at **N = 256** for
a photograph and **N = 1024** for a dense page. At 256, the photograph is fully legible and the page
is at 0.191. At 4096, the page reaches 0.764, but attention drops **0.779 → 0.180**. For the
photograph that is pure loss. For the page it is a real trade. **A fixed grid is the wrong size for
almost every input**, and that is the argument for dynamic resolution.

**And even at the best budget, the page still is not fully read.** {{eq:unreachable-legibility}}: for very
fine details, dilution costs more than legibility gains before everything becomes legible. That is
not a tuning failure. It is a different problem, belonging to {{ch:llm-long-context}}.

**The connector's ceiling is a steady tax, not a cliff.** This corrected the idea the chapter was
written to test. At **four facts**, where eight tokens ought to be plenty, a fixed-query connector
recovers only **0.213**, against full projection's **0.778**. It loses information even in the
simplest image ({{eq:uniform-tax}}), and the *task* decides whether you notice.

**This explains a piece of history that looks like a step backwards but is not.**
{{cite:li2023blip2}}'s Q-Former was efficient and correct for captioning, where a handful of facts
is the whole load. Documents need hundreds of facts, so the information was never there. The
connector did not get worse. The task started needing what it had always thrown away.

**A second limit belongs to the patch representation**, and the two combine unevenly. As fact
density rose 256-fold, T=8 lost **44%** and full projection lost **14%**
({{eq:compounding-ceilings}}). **Compression makes the system more fragile to exactly the busy
content that made compression attractive.** And the pooling control, a completely different way of
compressing that reaches the same number, confirms that the limit is the token count, not the
method.

Finally, the chapter's working habit: **most VLM failures belong to one part**, and the right first
question is *which one*. Small text is the tower. Counting and spatial relations are the tower's
training. Detail in busy images is the connector. Ignoring page five is the context budget. Fluent
made-up detail is the language model. Only two of those five are covered in this chapter. That is
the argument for reading the four chapters before it.

## 21. Further Reading

{{cite:alayrac2022flamingo}} for the design every later VLM inherited, and for interleaved
image-text sequences, which are what make reasoning across several images possible.
{{cite:li2023blip2}} for the Q-Former and its efficiency argument. It was correct for what it
measured; read it alongside {{eq:uniform-tax}}.
{{cite:liu2023llava}} for showing that a linear projection plus good data is enough. It is really a
paper about data.
{{cite:wang2024qwen2vl}} for dynamic resolution. Pay as much attention to its effect on cost as to
its effect on accuracy.
{{cite:mathew2021docvqa}} and {{cite:masry2022chartqa}} for the two benchmarks that expose the
failures a VLM inherits, rather than its own.
{{cite:radford2021clip}} for what the frozen tower learned, and what it did not.
