---
id: mm-multimodal-rag
number: 127
part: XIII
tier: full
status: draft
requires: [mm-clip, mm-vlms, mm-ocr, emb-what-they-are, emb-hybrid,
           rag-structured, rag-indexing]
provides: [mixed-modality-index, modality-bias-in-ranking, per-modality-centring,
           caption-versus-joint, attribute-dilution, modality-rank-fusion,
           multimodal-hybrid-retrieval]
citations: [radford2021clip, faysse2025colpali, khattab2020colbert,
            zhai2023siglip, kim2022donut, cormack2009rrf]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why putting two *modalities* (kinds of data, such as images and text)
  in one search index makes **modality**, not relevance, part of the ranking.
  You will also be able to measure that bias.
- Apply **per-modality centring**, a simple correction, and say why removing a
  direction that is the same for every item cannot lose any content.
- Describe the opposite ways two designs fail. One is *caption-then-embed*
  (describe the image in words, then search the words). The other is *joint
  embedding* (put the image itself into the search space). You will see why
  neither one wins at any level of caption coverage.
- Explain why the two designs work so well together.
- Compare {{cite:faysse2025colpali}}'s visual retrieval with both designs, and
  say what it gives up.

## 2. Why This Matters

{{ch:rag-structured}} left a question open. Once your collection contains pages
that are pictures, how do you *search* it? This chapter answers that question.
The answer has a trap in it, and {{ch:mm-clip}} already set that trap up.

**Put images and text in one index, and the ranking is decided partly by
modality.** Here "modality" just means whether an item is an image or a piece of
text. {{sec:9-practical-example}} builds an index that is half images and half
text. Every query has relevant answers of both kinds. Then it measures what comes
back: **83.4% text**. *Recall* is the share of the right answers that the search
actually finds. Image recall is **0.149**, while text recall is **0.418**. The
concepts are the same and equally present in both halves. Yet they are found at
very different rates, purely because of how they are stored. In plain words:
the search finds about 15 out of every 100 relevant images, but about 42 out of
every 100 relevant texts.

**That is not a bug in the retriever, and it is not a difference in content.**
(The *retriever* is the part of the system that fetches results.) It is
{{ch:mm-clip}}'s *modality gap* showing up in a ranked list. The modality gap is
the finding that images and texts sit in separate regions of the shared space. A
text query is compared with text items and gets one spread of similarity scores.
It is compared with images and gets a different, lower spread. When you sort the
merged list, you treat the two scales as if they were one. It is like ranking
students by their marks when one class was graded out of 100 and the other out of
80.

**And the fix is three lines of code.** Per-modality centring moves the text share
to **49.6%**. It more than doubles image recall, to **0.356**. You do not retrain
anything and you do not change the model.

The second half of the chapter is about a design choice. You can caption the image
and index the words. Or you can embed the image directly. Neither wins.
{{sec:9-practical-example}} measures **opposite** ways of failing. A caption index
finds an attribute the caption mentioned at **0.135**, and an attribute it did not
mention at **0.006**. A joint embedding scores about **0.06** for both. One loses
by *omission*: what was left out of the caption is gone. The other loses by
*superposition*: everything is piled into one vector, so each detail is faint.

{{maturity:ESTABLISHED}} Joint-space retrieval. {{maturity:EMERGING}} Visual
document retrieval ({{cite:faysse2025colpali}}), which skips the text layer
entirely.

## 3. Prerequisites

You will need several earlier chapters:

- {{ch:mm-clip}} for the shared space and the modality gap. This chapter shows
  what that finding means in practice.
- {{ch:emb-what-they-are}} for the *anisotropy* correction. Anisotropy means the
  vectors all lean in one shared direction. We reuse the same fix here.
- {{ch:emb-hybrid}} for *fusion*, which means merging the results of several
  searches. It comes back here as fusion *across modalities*.
- {{ch:mm-vlms}} for captioning, that is, having a model describe an image in
  words.
- {{ch:mm-ocr}} for the *artefact* argument: the idea that what you store, and
  can keep, matters as much as accuracy.
- {{ch:rag-indexing}} for the index that all of this lives in.

## 4. Intuitive Explanation

### One index, two scales

Say you have a collection of product photos and product descriptions. Both go into
the shared space. Both go into one vector index. A user types a query.

**The results will be mostly text, and not because the text is better.** Text
queries and text items are both text. So they sit in the same *cone* (the same
narrow region of the space) and score highly against each other. A photo of the
same product sits in the other cone. So it scores lower, on *every* query, no
matter what the photo shows.

**The retriever is sorting by a number that means different things for different
rows.** {{sec:9-practical-example}} measures the result: 83.4% text in an index
that is 50/50. A user would conclude "the image search is bad". That conclusion is
wrong. The images are being *outbid*, like a buyer at an auction who always offers
in a cheaper currency.

### Why centring works, and why it is safe

Here is the fix. For each modality, work out the average (mean) vector of all its
items. Subtract that mean from every item of that modality. Then *renormalise*,
which means rescale each vector back to length 1.

It is worth being exact about why this is safe. **The offset between the two
clouds tells you nothing about which item is relevant.** It is the same vector for
every image. So it cannot tell one image apart from another. {{ch:mm-clip}} also
showed that it moves when you change the temperature, the batch size or the random
seed. In other words, it is a side effect of the training run, not a property of
the content.

**Removing a direction that is the same for every item cannot remove content that
differs between items.** That is the same argument {{ch:emb-what-they-are}} made
for anisotropy. It is why this fix costs almost nothing. Think of a class where
every test score was pushed up by the same 10 bonus points. Taking the 10 points
away does not change who did best.

### Two ways to make an image searchable

> **Caption it.** Describe the image in words, then index the words. The index is
> *text*. So *lexical search* (matching exact words) works, a person can read any
> entry, and you can re-embed the words later without touching the images. But
> everything the captioner did not mention is **gone**.
>
> **Embed it.** Put the image directly into the shared space. Nothing is left out.
> But everything is **diluted**: it is all squeezed together into one vector.

The natural instinct is to call the caption "lossy" and the embedding "lossless".
In fact both lose. They lose different things, and {{sec:9-practical-example}}
measures which.

**The caption is better on what it covers**: 0.135 against 0.061. Here is why. A
caption that mentions two things gives each of them half of the vector. An
embedding that carries eight things gives each one an eighth. **When you keep fewer
things, the ones you keep are louder.** It is like a short shopping list: each item
stands out more than on a list of forty.

**And the caption is blind outside what it covers**: 0.006, which is essentially
never.

**No coverage setting fixes both problems.** *Coverage* is the share of an image's
attributes that the caption mentions. Raising coverage helps with omitted
attributes only by leaving fewer of them out. And it *lowers* the score on the
mentioned ones, from 0.135 to 0.064. A captioner that describes everything has
rebuilt the very dilution it was trying to avoid.

### Which is why you build both

The two ways of failing fit together, like two halves of a puzzle. So if you take
the *union* (the results of both together), you keep the strength of each.
{{sec:9-practical-example}}'s hybrid beats both at every level of coverage.

**And there are reasons to keep captions beyond the table**, exactly as with
{{ch:mm-ocr}}'s text layer. A caption index is text. That gives you three things.
It supports lexical search for an exact product code ({{ch:emb-hybrid}}). A person
can read it when they check why a result came up. And you can re-embed it when the
model changes **without re-encoding the images**. A joint embedding, by contrast,
must be rebuilt in full every time you upgrade the model.

### Or skip the text entirely

Recall {{cite:faysse2025colpali}}'s argument from {{ch:rag-structured}}. For
scanned documents or documents with complex layout, you embed the *page image*
using a vision-language model. Then you match it using *late interaction*
({{cite:khattab2020colbert}}). Late interaction keeps a separate vector for each
small piece and compares the query with every piece. This needs no OCR (reading
text out of an image), no captioning and no layout parsing. So you also avoid all
the ways those steps can fail.

**What it costs is storage and the text layer.** Late interaction stores many
vectors per page ({{ch:emb-reranking}}). And you get no words. That means no
lexical search, no way to cite an exact span of text, and no easy way for a person
to audit a result.

## 5. Formal Explanation

### 5.1 Ranking across modalities

Take a query $q$ and items $x$ of modality $m(x)$. A single ranked list sorts the
items by their score $s(q, x)$. But the scores follow different distributions
depending on the modality:

$$ s(q, x) \mid m(x) = \text{text} \;\sim\; \mathcal{D}_T, \qquad s(q, x) \mid m(x) = \text{image} \;\sim\; \mathcal{D}_I, \qquad \mathbb{E}[\mathcal{D}_T] > \mathbb{E}[\mathcal{D}_I] $$ (eq:modality-score-shift)

In plain words: text items, on average, score higher than image items. So, for a
fixed level of relevance, an item's rank depends on its modality:

$$ \Prob[x \in \text{top-}k] = f\big(\text{relevance}(x),\; m(x)\big) \quad \text{— } m \text{ should not be an argument} $$ (eq:modality-bias-in-ranking)

**{{eq:modality-bias-in-ranking}} is the defect.** Modality is a *nuisance
variable*: something that should not affect the answer but does. Here it has
crept into the ranking function. The chance of landing in the top results should
depend only on relevance.

### 5.2 Per-modality centring

$$ \tilde{x} = \frac{x - \mu_{m(x)}}{\|x - \mu_{m(x)}\|}, \qquad \mu_m = \frac{1}{|X_m|}\sum_{x \in X_m} x $$ (eq:per-modality-centring)

The first part says: subtract the mean of the item's own modality, then rescale to
length 1. The second part defines that mean as the average of all items of that
modality. Since $\mu_m$ is the same for every item within a modality, it plays no
part in telling items of that modality apart (*within-modality* discrimination):

$$ \langle x_1 - \mu_m,\; x_2 - \mu_m\rangle \text{ preserves relative structure of } X_m $$ (eq:centring-is-safe)

In plain words: after centring, two images still relate to each other exactly as
before. Centring also removes the offset *between* modalities. {{ch:mm-clip}}'s
{{eq:modality-gap}} showed that the training objective does not control this
offset at all. **If a component has zero variance across items, meaning it is
identical for all of them, removing it cannot remove information about the
items.**

### 5.3 Caption coverage

Let an image have a set of attributes $A$, with $|A| = K$ of them. Let the caption
mention a subset $C \subseteq A$, with $|C| = cK$. So c is the fraction covered.
Then

$$ \Prob[\text{query about } a \text{ retrieves the image}] = \begin{cases} r_{\text{cap}}(|C|) & a \in C \\ \approx 0 & a \notin C \end{cases} $$ (eq:caption-coverage)

**The second line is a hard zero, not just a small number.** If the caption did
not mention the attribute, the attribute is not in the index at all. No query can
find what was never written down.

### 5.4 Attribute dilution

Now build a vector by adding up $n$ attribute directions and then normalising it.
Each attribute gets a weight $\approx 1/\sqrt{n}$, roughly one over the square
root of the number of attributes. So the similarity to a
query about a single attribute is

$$ s(q_a, v) \approx \frac{1}{\sqrt{n}} \quad \Longrightarrow \quad r(n) \text{ decreasing in } n $$ (eq:attribute-dilution)

In plain words: the more things one vector has to carry, the weaker each one is,
and the harder each one is to find. This is {{ch:rag-chunking}}'s
{{eq:chunk-dilution}} in a new setting. There, a long chunk of text diluted each
sentence. Here, a busy image dilutes each attribute. It explains the caption's
advantage on the attributes it covers: the caption carries $n = cK$ attributes,
while the joint embedding carries $K$. It also gives the cost of raising coverage:

$$ \frac{r_{\text{cap}}(cK)}{r_{\text{joint}}(K)} \approx \frac{1}{\sqrt{c}} \quad\longrightarrow\quad 1 \text{ as } c \to 1 $$ (eq:coverage-tradeoff)

**{{eq:coverage-tradeoff}} says you cannot tune the trade away.** At $c \to 1$
(full coverage) the caption *is* the joint embedding. The measured values are
0.064 against 0.063, nearly identical. So full coverage buys nothing. Partial
coverage buys sharper results on what it mentions, at the price of being blind to
the rest.

### 5.5 Why the hybrid wins

The two indexes fail on **disjoint** sets, meaning sets that do not overlap. The
caption fails on $A \setminus C$, the attributes it left out. The joint embedding
fails everywhere, but only mildly. If you combine both result lists at depth
$k$, you get

$$ \text{recall}_{\cup} \approx 1 - \big(1 - r_{\text{cap}}\big)\big(1 - r_{\text{joint}}\big) $$ (eq:multimodal-union)

Read it like this. The chance that the union misses is the chance that the caption
misses times the chance that the joint embedding misses. One minus that is the
chance that at least one of them finds it. This beats both indexes whenever their
failures are not perfectly correlated. Here they are close to independent by
design. One depends on the captioner's choices. The other depends on geometry. This
is {{ch:emb-hybrid}}'s {{eq:retriever-overlap}} argument, with modality in place of
retriever. It is like asking two friends with different blind spots: together they
miss less than either alone.

### 5.6 The artefact asymmetry, again

$$ \text{caption index: rebuild on model change} = \text{re-embed text}, \qquad \text{joint index} = \text{re-encode every image} $$ (eq:reindex-asymmetry)

A caption lasts in a way an embedding does not. The words survive every model
upgrade. But {{ch:emb-what-they-are}}'s *versioned-schema rule* (never mix vectors
from different model versions) means the vectors do not survive. So when the model
changes, a caption index only needs its text re-embedded, which is cheap. A joint
index needs every image re-encoded. **This is the same argument as
{{ch:mm-ocr}}'s {{eq:different-artefacts}}**, one layer higher up.

## 6. Mathematical Foundation

### 6.1 The bias, and what centring recovers

These were measured at depth 20 (the top 20 results) in a 50/50 index:

| | image recall | text recall | share of results that are text |
|---|---|---|---|
| raw | **0.149** | 0.418 | **83.4%** |
| centred | **0.356** | 0.358 | **49.6%** |

You can read three things from this table.

First, **the text share moves to almost exactly the index's real make-up (49.6%
against a true 50%)**. The bias is not just reduced. It is removed.

Second, **the two recalls become equal** (0.356 against 0.358). That is what
{{eq:modality-bias-in-ranking}} predicts once $m$ stops being an input to the
ranking.

Third, image recall **more than doubles**.

Notice that text recall *falls*, from 0.418 to 0.358. That is the right behaviour.
Text was taking up places in the results that it had not earned. The total number
of results is fixed at $k$, so when images get their fair share, text gets fewer
places. It is like a queue where one group had been allowed to cut in.

### 6.2 The dilution advantage, worked

Use {{eq:attribute-dilution}}. With $K = 8$ attributes and coverage $c = 0.25$, the
caption carries $n =
2$ attributes:

$$ \frac{s_{\text{cap}}}{s_{\text{joint}}} = \frac{1/\sqrt{2}}{1/\sqrt{8}} = 2.0 $$ (eq:dilution-advantage)

Compare that with the measured recall ratio, $0.135 / 0.061 = 2.2$. The prediction
is about *similarity*, but the measurement is *recall@k* (the share of right answers
found in the top k). Recall rises when similarity rises, but not in a straight
line. So agreement to within 10% is as close as this comparison can honestly claim.

> **MATH NOTE:** {{eq:dilution-advantage}} predicts that the caption's advantage
> keeps growing as coverage falls, with no limit. At $c \to 0$, a caption with one
> attribute would be a perfect retriever for that one attribute. The table shows
> this too (0.135 at $c=0.25$, falling steadily as coverage rises). But look at the
> *omitted* column. It is what stops this being an argument for one-word captions.
> The advantage is paid for entirely by making $|A \setminus C|$ larger, that is,
> by leaving more attributes out. There is no free concentration.

### 6.3 The union, checked

Take $c = 0.75$. Then $r_{\text{cap}} \approx 0.076$ for mentioned attributes and
$0.006$ for omitted ones. Meanwhile $r_{\text{joint}} \approx 0.063$ for all of
them. Average the caption over the 75/25 split of mentioned to omitted attributes:

$$ \bar{r}_{\text{cap}} = 0.75(0.076) + 0.25(0.006) = 0.059 $$

Then {{eq:multimodal-union}} predicts $1 - (1-0.059)(1-0.063) = 0.118$. The
measured value is **0.110**. That is close. The small shortfall comes from
correlation, which the equation assumes away. Both indexes are a bit more likely to
find an image whose attribute happens to be rare. So their successes overlap a
little, and the union gains slightly less than the formula expects.

## 7. Internal Mechanics

```mermaid {#fig:multimodal-index caption="Three routes from an image to a searchable index, and what each leaves behind. The caption route produces text — lexically searchable, auditable, cheap to re-embed (eq:reindex-asymmetry) — and discards whatever was not described. The joint route keeps everything and dilutes it. The visual route skips words entirely and pays in storage."}
flowchart TB
    IM["image / page"] --> CAP["caption it<br/>(ch:mm-vlms)"]
    IM --> JNT["embed into shared space<br/>(ch:mm-clip)"]
    IM --> VIS["embed page patches<br/>(cite:faysse2025colpali)"]
    CAP --> TXT[("text index<br/>lexical + dense")]
    JNT --> VEC[("one vector per image")]
    VIS --> MV[("many vectors per page")]
    TXT --> FUSE["fuse by RANK<br/>(ch:emb-hybrid)"]
    VEC --> FUSE
    MV --> FUSE
    VEC -.->|"needs per-modality<br/>centring first"| FUSE
    FUSE --> R["results"]
```

### 7.1 The centring recipe

1. Compute $\mu_m$ for each modality **over the whole collection**, not per query.
2. At index time, subtract the mean from every item and renormalise it.
3. **Centre the query with the mean of the modality it is written in.** A text
   query gets $\mu_T$.
4. Recompute $\mu_m$ when the make-up of the collection changes a lot.

Step 3 is the one people forget. If you skip it, you only apply half the
correction.

**There is an alternative that avoids the problem entirely.** Search within each
modality separately, then merge the lists by *rank* ({{cite:cormack2009rrf}}).
Rank fusion looks only at positions (first, second, third), never at raw scores.
So it never compares the two score scales, and {{eq:modality-score-shift}} cannot
cause harm. It is the right choice when the modalities' score distributions are
very different or keep changing.

### 7.2 What to caption for

A captioner writes what is *salient*: what stands out to the eye. Retrieval needs
what is *distinctive*: what tells this image apart from others. Those are not the
same. The gap between them is exactly where {{eq:caption-coverage}}'s hard zero
lives.

What this means in practice:

- **Prompt the captioner for the attributes people will search by**, not for a
  nice description. "List the visible text, brand marks, colours, and object
  counts" works better than "describe this image".
- **Extract text separately.** Text read out by OCR is exact and can be searched
  word for word. A caption that paraphrases that text is neither exact nor
  searchable that way.
- **Store the caption**, not just its embedding. The caption is the lasting
  artefact ({{eq:reindex-asymmetry}}).

### 7.3 When visual retrieval is the answer

{{cite:faysse2025colpali}} wins where *parsing* is what fails: scanned pages, dense
tables, forms and handwriting. It wins because it removes the step that was losing
information, rather than trying to improve that step.

**It is a poor default for photographs.** Photos never needed OCR, and a caption
plus a joint embedding is much cheaper. It also carries {{ch:emb-reranking}}'s
late-interaction storage cost: many vectors per page instead of one.

There is a subtler reason it works so well on documents. It is worth naming,
because it connects the two halves of this chapter. A page is an unusually *dense*
item: dozens of separate facts in one image. So {{eq:attribute-dilution}} punishes
any single-vector version of it very hard. And a caption of a page is hopeless,
because no short summary can cover everything someone might search for on a page.
Late interaction avoids both problems by refusing to summarise. Every small patch
of the page keeps its own vector. Nothing is averaged and nothing is left out.
**The technique wins on documents not because pages are hard to see, but because
they are packed with information.** That is exactly the situation where both
cheaper methods fail.

## 8. Implementation

```python {tier=A name=mixed-modality-index}
"""A mixed-modality index, and what the modality gap does to it.

ch:mm-clip measured the modality gap and warned that no single similarity
threshold means the same thing across modalities. This listing shows the
operational consequence, which is worse than a threshold problem: put images and
texts in ONE index, query it, and the ranking is decided partly by modality rather
than by relevance (eq:modality-bias-in-ranking).

Nothing here is a bug in the retriever. Within-modality similarities live on a
different scale from cross-modality ones, so sorting one merged list by score is
sorting quantities that are not commensurable -- and the errors are systematic by
modality rather than random.

The fix is the one ch:emb-what-they-are used for anisotropy, and it is three
lines.
"""
import numpy as np

rng = np.random.default_rng(101)

DIM = 48
N_CONCEPT = 500
N_IMG = N_TXT = 3000
K = 20                       # retrieval depth
N_QUERY = 1500


def unit(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


# A shared space with a genuine modality offset: both modalities encode the same
# concepts, and each sits in its own cone (ch:mm-clip, eq:modality-gap).
concept = unit(rng.normal(size=(N_CONCEPT, DIM)))
off_img = unit(rng.normal(size=DIM)) * 0.55
off_txt = unit(rng.normal(size=DIM)) * 0.55

img_c = rng.integers(0, N_CONCEPT, size=N_IMG)
txt_c = rng.integers(0, N_CONCEPT, size=N_TXT)
IMG = unit(concept[img_c] + off_img + 0.20 * rng.normal(size=(N_IMG, DIM)))
TXT = unit(concept[txt_c] + off_txt + 0.20 * rng.normal(size=(N_TXT, DIM)))

BANK = np.vstack([IMG, TXT])
IS_TXT = np.concatenate([np.zeros(N_IMG, bool), np.ones(N_TXT, bool)])
BANK_C = np.concatenate([img_c, txt_c])


def centred_bank():
    """Per-modality centring: subtract each modality's own mean, renormalise.
    This removes the shared offset that is a property of the training run rather
    than of the content (eq:per-modality-centring)."""
    b = BANK.copy()
    b[~IS_TXT] -= BANK[~IS_TXT].mean(0)
    b[IS_TXT] -= BANK[IS_TXT].mean(0)
    return unit(b)


BANK_CENT = centred_bank()


def evaluate(bank, centre_query):
    """Query with TEXT. Relevant items are those sharing the query's concept,
    and they exist in both modalities."""
    rec_i = rec_t = 0.0
    share_txt = 0.0
    n = 0
    for _ in range(N_QUERY):
        c = int(rng.integers(0, N_CONCEPT))
        rel = np.where(BANK_C == c)[0]
        if len(rel) < 2 or not (IS_TXT[rel].any() and (~IS_TXT[rel]).any()):
            continue
        q = unit(concept[c] + off_txt + 0.20 * rng.normal(size=DIM))
        if centre_query:
            q = unit(q - BANK[IS_TXT].mean(0))
        top = np.argpartition(-(bank @ q), K)[:K]
        rel_i, rel_t = rel[~IS_TXT[rel]], rel[IS_TXT[rel]]
        rec_i += np.isin(rel_i, top).mean()
        rec_t += np.isin(rel_t, top).mean()
        share_txt += IS_TXT[top].mean()
        n += 1
    return rec_i / n, rec_t / n, share_txt / n


print(f"index: {N_IMG} images + {N_TXT} texts in one shared space; "
      f"text queries; depth {K}\n")
print(f"{'setup':<34}{'recall: images':>16}{'recall: texts':>15}"
      f"{'% of results that are text':>28}")
print("-" * 93)

raw = evaluate(BANK, centre_query=False)
print(f"{'raw shared space':<34}{raw[0]:>16.3f}{raw[1]:>15.3f}{raw[2]:>28.1%}")

cen = evaluate(BANK_CENT, centre_query=True)
print(f"{'per-modality centred':<34}{cen[0]:>16.3f}{cen[1]:>15.3f}{cen[2]:>28.1%}")

print(f"""
The last column is the finding. Half the index is images and half is text, and
the relevant set for every query contains both -- so a retriever that ranked
purely by relevance would return roughly half of each. The raw shared space
returns {raw[2]:.1%} text.

That is not the retriever preferring text because text is more relevant. It is
eq:modality-bias-in-ranking: a text query is compared against text items with
one similarity distribution and against image items with another, and the merged
list is sorted as though the two scales were the same. The modality with the
higher-scoring distribution wins slots regardless of content.

Read the recall columns for what that costs. Image recall is {raw[0]:.3f} against
text recall's {raw[1]:.3f} -- the same concepts, equally present, retrieved at
very different rates purely because of which modality they are stored in. A user
searching this index would conclude the image collection is poor. It is not; it
is being outbid.

Per-modality centring removes the shared offset, and the second row is what
happens: the text share moves to {cen[2]:.1%} and image recall rises from
{raw[0]:.3f} to {cen[0]:.3f}. The fix is subtracting each modality's own mean and
renormalising -- three lines, no retraining, no model change.

Note that text recall FALLS, from {raw[1]:.3f} to {cen[1]:.3f}, and that is
correct rather than a regression: the depth is fixed at {K}, so text had been
occupying slots it did not earn. The two recalls end up equal, which is what
"modality is no longer part of the ranking" looks like.

Note WHY it works, because the reason is the same one ch:emb-what-they-are gave
for anisotropy. The offset between the two clouds is a property of the training
run rather than of any item's content: it moves with temperature, batch size and
initialisation. Subtracting a per-modality mean removes a component that carries
no information about which item is relevant, and removing a constant direction
cannot lose content that varies between items (eq:centring-is-safe).

The operational rule is narrow and worth stating plainly. If your index contains
one modality, raw similarities are fine. If it contains two and you rank them in
one list, centre per modality first -- or rank within each modality separately and
merge by rank rather than by score, which is ch:emb-hybrid's fusion argument
applied across modalities instead of across retrievers.""")
```

The first listing fixes the index. The second listing asks a different question:
what should go into the index in the first place?

```python {tier=A name=caption-versus-joint}
"""Caption it, or embed it? Two ways to make an image searchable.

  CAPTION-THEN-EMBED   describe the image in words, embed the words. The index
                       is text, so ch:emb-hybrid's lexical machinery works, the
                       entry is human-readable, and everything the captioner did
                       not mention is GONE (eq:caption-coverage).
  JOINT EMBEDDING      put the image straight into a shared space
                       (ch:mm-clip). Nothing is selected away, and everything is
                       diluted together into one vector (eq:attribute-dilution).

The trade is not "lossy versus lossless". Both lose. They lose DIFFERENT things,
and this listing measures which -- by asking, for each image attribute, whether a
query about that attribute finds the image.
"""
import numpy as np

rng = np.random.default_rng(107)

DIM = 64
N_ATTR = 900               # attribute vocabulary
N_IMG = 4000
ATTR_PER_IMG = 8
K = 25                     # retrieval depth
N_QUERY = 1800


def unit(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


attr = unit(rng.normal(size=(N_ATTR, DIM)))
img_attrs = np.array([rng.choice(N_ATTR, ATTR_PER_IMG, replace=False)
                      for _ in range(N_IMG)])


def build(coverage):
    """Joint embedding holds all ATTR_PER_IMG attributes; the caption holds a
    `coverage` fraction of them, chosen at random."""
    joint = np.zeros((N_IMG, DIM))
    cap = np.zeros((N_IMG, DIM))
    n_cap = max(int(round(coverage * ATTR_PER_IMG)), 1)
    captioned = np.zeros((N_IMG, ATTR_PER_IMG), dtype=bool)
    for i in range(N_IMG):
        joint[i] = attr[img_attrs[i]].sum(0)
        pick = rng.choice(ATTR_PER_IMG, n_cap, replace=False)
        captioned[i, pick] = True
        cap[i] = attr[img_attrs[i][pick]].sum(0)
    joint = unit(joint + 0.25 * rng.normal(size=joint.shape))
    cap = unit(cap + 0.25 * rng.normal(size=cap.shape))
    return joint, cap, captioned


def recall(bank_score, target_attr, was_captioned):
    """Recall@K for queries about a given attribute, split by whether the
    captioner happened to mention it."""
    hits = {True: [0, 0], False: [0, 0]}
    for t in range(len(target_attr)):
        j = target_attr[t]
        rel = np.where((img_attrs == j).any(axis=1))[0]
        if len(rel) == 0:
            continue
        q = unit(attr[j] + 0.25 * rng.normal(size=DIM))
        top = np.argpartition(-(bank_score @ q), K)[:K]
        for i in rel:
            slot = bool(was_captioned[i, list(img_attrs[i]).index(j)])
            hits[slot][0] += int(i in top)
            hits[slot][1] += 1
    return {k: (v[0] / v[1] if v[1] else 0.0) for k, v in hits.items()}


COVERAGES = (0.25, 0.5, 0.75, 1.0)
targets = rng.integers(0, N_ATTR, size=N_QUERY)

_per = N_IMG * ATTR_PER_IMG / N_ATTR
print(f"{N_IMG} images, {ATTR_PER_IMG} attributes each, "
      f"{N_ATTR} attribute types, depth {K}.")
print(f"About {_per:.0f} images share any attribute, and a query names one "
      f"attribute out of eight present, so absolute recall is low by "
      f"construction -- read the RATIOS between columns, not the levels.")
print()
print(f"{'caption covers':>15}{'':>3}{'CAPTION index':>26}{'':>3}"
      f"{'JOINT embedding':>26}{'':>3}{'hybrid':>9}")
print(f"{'':>15}{'':>3}{'mentioned':>13}{'omitted':>13}{'':>3}"
      f"{'mentioned':>13}{'omitted':>13}{'':>3}{'overall':>9}")
print("-" * 100)

rows = {}
for cov in COVERAGES:
    joint, cap, captioned = build(cov)
    rc = recall(cap, targets, captioned)
    rj = recall(joint, targets, captioned)
    # Hybrid: an item is found if EITHER index finds it (eq:multimodal-union).
    hyb_num = hyb_den = 0
    for t in range(0, len(targets), 3):
        j = targets[t]
        rel = np.where((img_attrs == j).any(axis=1))[0]
        if len(rel) == 0:
            continue
        q = unit(attr[j] + 0.25 * rng.normal(size=DIM))
        tc = set(np.argpartition(-(cap @ q), K)[:K].tolist())
        tj = set(np.argpartition(-(joint @ q), K)[:K].tolist())
        both = tc | tj
        hyb_num += sum(int(i in both) for i in rel)
        hyb_den += len(rel)
    hyb = hyb_num / max(hyb_den, 1)
    rows[cov] = (rc[True], rc[False], rj[True], rj[False], hyb)
    print(f"{cov:>15.2f}{'':>3}{rc[True]:>13.3f}{rc[False]:>13.3f}{'':>3}"
          f"{rj[True]:>13.3f}{rj[False]:>13.3f}{'':>3}{hyb:>9.3f}")

lo, hi = rows[0.25], rows[1.0]
print(f"""
Read the two "omitted" columns against each other, because that is the whole
comparison. When the captioner did not mention an attribute, the caption index
finds the image {lo[1]:.3f} of the time at 25% coverage -- essentially never,
because the information is not in the index at all (eq:caption-coverage). The
joint embedding finds the same images {lo[3]:.3f} of the time, because nothing
was selected away: every attribute is in the vector, just diluted.

Now the "mentioned" columns, which is the other half and the one that explains
why captions persist. When the captioner DID mention the attribute, the caption
index finds it {lo[0]:.3f} against the joint embedding's {lo[2]:.3f}. The caption
is BETTER on what it covers, and the reason is dilution
(eq:attribute-dilution): a caption mentioning two attributes puts each at half
weight, while a joint embedding carrying eight puts each at an eighth. Selecting
fewer things makes the survivors louder.

So the two failure modes are opposite. A caption index is precise about a subset
and blind outside it; a joint embedding is uniformly mediocre about everything.
Neither is "lossy" in the same sense -- one loses by omission and the other by
superposition.

Follow the coverage sweep and the caption index improves on omitted attributes
for a trivial reason (there are fewer of them) while its mentioned-attribute
score DROPS, from {lo[0]:.3f} to {hi[0]:.3f}. At full coverage the caption has
become the joint embedding -- {hi[0]:.3f} against {hi[2]:.3f} -- which is
eq:coverage-tradeoff arriving exactly: a captioner that describes everything has
recreated the dilution it was avoiding. There is no coverage setting at which
captions dominate on both columns.

The hybrid column is the practical answer and it beats both at every coverage.
That is not surprising once the failure modes are stated -- they are
complementary, so a union recovers the caption's precision on mentioned
attributes and the joint embedding's coverage on omitted ones
(eq:multimodal-union). It is ch:emb-hybrid's argument with modality standing in
for retriever.

And the reason to prefer captions goes beyond this table, exactly as
ch:mm-ocr's did. A caption index is TEXT: it supports lexical search for an exact
product code, it is human-readable when someone audits a result, it can be
diffed, and it can be re-embedded when the model changes without re-encoding the
images. A joint embedding supports none of that and must be rebuilt in full on
every model upgrade (eq:reindex-asymmetry). Build both.""")
```

## 9. Practical Example

**Modality enters the ranking.** Take an index that is half images and half text.
Every query has relevant answers of both kinds. A raw shared space (no correction)
returns **83.4% text**. Image recall is **0.149** and text recall is **0.418**. The
concepts are the same, and they are equally present in both halves.

**A user would conclude the image search is bad. In fact the images are being
outbid.** This is {{eq:modality-bias-in-ranking}}: modality is a nuisance variable
that has crept into the ranking function. It happens because
{{eq:modality-score-shift}} puts the two kinds of comparison on different scales,
and one sorted list treats them as a single scale.

**Per-modality centring removes the bias, rather than just reducing it.** The text
share moves to **49.6%**, which is almost exactly the index's true make-up. Image
recall **more than doubles, to 0.356**.

> **IMPORTANT:** Text recall *falls*, from 0.418 to 0.358. This is correct
> behaviour, not a step backwards. The depth is fixed at 20 results, so text had
> been taking places it did not earn. **The two recalls end up equal, 0.356
> against 0.358. That is what "modality is no longer part of the ranking" looks
> like.** And {{eq:centring-is-safe}} explains why the fix costs nothing. The
> offset is the same for every item within a modality. So removing it cannot
> remove anything that tells one item apart from another.

**Caption and joint embedding fail in opposite directions.** On an attribute the
captioner mentioned, the caption index scores **0.135**, against the joint
embedding's **0.061**. On an attribute it left out, the caption scores **0.006**,
against **0.062**. In plain words: the caption is about twice as good on what it
mentions, and close to useless on what it does not.

**The caption's advantage comes from dilution, not from quality.**
{{eq:dilution-advantage}} predicts a factor of 2.0, because the caption carries two
attributes instead of eight. The measured factor is 2.2. **When you keep fewer
things, the ones you keep are louder.** But the caption pays for that entirely by
making the set of left-out attributes larger.

**And you cannot tune the trade away.** As you raise coverage, the score on
mentioned attributes falls steadily, **0.135 → 0.064**. At full coverage the
caption *is* the joint embedding: 0.064 against 0.063, exactly as
{{eq:coverage-tradeoff}} says. **A captioner that describes everything has rebuilt
the very dilution it was trying to avoid.**

**So build both.** The hybrid beats both at every coverage. That is because the two
failures are close to independent by design. One depends on the captioner's
choices, the other on geometry. {{eq:multimodal-union}} predicted 0.118 at 75%
coverage. The measurement was 0.110. The small gap is the correlation that the
formula assumes away.

**And the caption's real advantage is not in this table.** A caption is text. You
can search it word for word for an exact code. A person can read it during an
audit. And you can re-embed it after a model upgrade **without re-encoding a single
image** ({{eq:reindex-asymmetry}}).

## 10. Production Considerations

These are the rules to follow when you run this in a real system.

**Centre per modality before you rank a mixed index.** Remember to centre the query
too. That is the step people forget.

**Or fuse by rank** ({{cite:cormack2009rrf}}). Rank fusion never compares the two
score scales at all. It is the safer default when the score distributions keep
changing.

**Recompute the modality means when the make-up of the collection changes.**

**Prompt captioners for attributes people will search by**, not for pleasant
descriptions. What stands out to the eye (salience) and what tells items apart
(distinctiveness) are different targets.

**Extract text separately instead of having the captioner describe it.** Text read
by OCR is exact and can be searched word for word. A paraphrase is neither.

**Store the caption, not only its embedding.**
{{eq:reindex-asymmetry}} is the whole argument for this.

**Never mix embeddings from two model versions in one index.** This is
{{ch:emb-what-they-are}}'s rule. The modality gap gives it a second reason: the gap
itself moves from one training run to the next.

**Use visual retrieval where parsing is what fails**, not as a general default.
It costs storage: many vectors per page.

## 11. Common Mistakes

**Ranking two modalities in one list using raw scores.** The scales differ, so the
ranking is biased.

**Centring the collection but forgetting to centre the query.** This applies only
half the fix.

**Concluding that the image collection is poor** when it is simply being outbid.

**Treating a joint embedding as lossless.** It dilutes every detail.

**Captioning to describe the image rather than to make it searchable.**

**Throwing away captions once you have embeddings.** You lose the lasting text.

**Using one similarity threshold for all modalities.** Scores mean different
things for images and text. This is {{ch:mm-clip}}'s warning again.

## 12. Failure Modes

Each failure below has a *symptom* (what you see) and a *cause* (why it happens).

**Modality-skewed results.** Symptom: one modality fills every results page.
Cause: {{eq:modality-bias-in-ranking}}. To detect it, log the modality mix of your
results and compare it with the index's make-up. It is a one-line check that almost
nobody runs.

**Invisible attributes.** Symptom: images are never found by a property that you
can plainly see in them. Cause: {{eq:caption-coverage}}'s hard zero. The caption
never mentioned it.

**Diluted specifics.** Symptom: a distinctive detail in a busy image cannot be
found. Cause: {{eq:attribute-dilution}}. Too many things share one vector.

**Version skew.** Symptom: retrieval gets worse after a model upgrade, with no code
change. Cause: vectors from different model versions mixed together, plus a modality
gap that has moved.

**Threshold nonsense.** Symptom: a relevance cutoff behaves differently for each
modality.

**Storage surprise from visual retrieval.** Symptom: the index is an order of
magnitude (about ten times) bigger than you forecast. Cause: late interaction's
many vectors per page.

## 13. Alternatives

| Approach | Trades away | When it wins |
|---|---|---|
| joint embedding only | lexical search, auditability, cheap reindex | photos, semantic queries |
| caption only | anything undescribed | when captions are curated and complete |
| caption + joint (hybrid) | one more index | almost always — measured best at every coverage |
| rank fusion instead of centring | score-level control | unstable or very different score distributions |
| visual page retrieval ({{cite:faysse2025colpali}}) | text layer, storage | scanned or layout-heavy documents |
| OCR text + lexical ({{ch:mm-ocr}}) | semantic matching | exact codes, identifiers, quotes |

**The bottom two rows work together; they are not rivals.** A document system
usually wants both. Visual retrieval catches meaning and layout, and OCR text
catches exact codes. This is {{ch:mm-ocr}}'s hybrid conclusion showing up again, now
at the retrieval layer.

## 14. Evaluation

**Report the modality mix of results** next to recall. It is the test for
{{eq:modality-bias-in-ranking}}, and it costs nothing.

**Measure recall for each modality separately**, never pooled together. A pooled
number hid a split of 0.149 against 0.418.

**Evaluate captioned and uncaptioned attributes separately.**
{{eq:caption-coverage}} makes them two different groups that behave very
differently.

**Measure caption coverage directly.** Take a sample of images. List their
searchable attributes by hand. Then check how many of them the captioner
mentioned. This number decides which design you should use, and it is rarely known.

**Report index size and the cost of rebuilding the index** with any retrieval
comparison. {{eq:reindex-asymmetry}} is a real difference in day-to-day running
costs.

**Test cross-modal queries (text finding images) and within-modal queries (text
finding text) separately.**

## 15. Advanced Concepts

**Late interaction across modalities.** {{maturity:EMERGING}}
{{cite:faysse2025colpali}} takes {{cite:khattab2020colbert}}'s idea of many vectors
per item and applies it to page images. This avoids {{eq:attribute-dilution}}
entirely. Nothing is added up into one vector, so nothing is diluted. It pays in
storage, which is the same trade {{ch:emb-reranking}} priced.

**Centring as a general way to remove nuisance.** {{maturity:MATURE}}
{{eq:per-modality-centring}} is one example of a wider pattern. Find a direction
that is the same for everything in a group and says nothing useful about which item
is which. Then subtract it. Anisotropy correction, per-document contextual
augmentation, and this chapter's fix are all the same operation on different
groupings.

**Learned gap closure.** {{maturity:EMERGING}} Since
{{eq:modality-gap}} is not controlled by the training objective, you can train a
small mapping afterwards that lines the two clouds up. Whether that helps depends
on whether anything later in the system uses absolute scores. For pure ranking
within one modality it changes nothing.

**Structured multimodal retrieval.** {{maturity:EMERGING}} An image's *metadata*
(when it was taken, where, its product ID) is structured data.
{{ch:rag-structured}} says you should query such data directly rather than embed it.
The strongest multimodal systems usually *filter, then rank*: they narrow the
candidates with metadata first, then sort the rest. They do not embed everything.

**Caption generation as index construction.** {{maturity:EMERGING}} If a caption
is an index entry rather than a description, it should be *written for retrieval*.
List the attributes, include any extracted text word for word, and avoid flowing
prose. Almost nobody prompts captioners this way. Yet it is the cheapest
improvement you can make to a multimodal index.

**The open question is what a shared embedding space actually shares.**
{{maturity:EXPERIMENTAL}} Searching across modalities assumes that an image and a
paragraph can be "near" each other in a way that predicts usefulness. The evidence
for this is strongest exactly where the pairs were *supervised*, meaning the model
was trained on matched examples: captions and their images. For a diagram and the
prose that explains it, the pairing is looser, and retrieval quality drops
accordingly. **The modality gap is not a constant you can simply correct. It
depends on how the pair was learned.** No number in this chapter separates those
two possibilities.

## 16. Connection to Previous Chapters

This chapter ties together many earlier ones.

- {{ch:mm-clip}}'s {{eq:modality-gap}} is what {{eq:modality-bias-in-ranking}}
  turns into a practical problem. Its warning about thresholds becomes a ranking
  defect here.
- {{ch:emb-what-they-are}}'s anisotropy correction is
  {{eq:per-modality-centring}} applied to a different grouping.
- {{ch:rag-chunking}}'s {{eq:chunk-dilution}} is {{eq:attribute-dilution}}, with
  attributes in place of sentences.
- {{ch:emb-hybrid}}'s fusion argument becomes {{eq:multimodal-union}}, with
  modality in place of retriever.
- {{ch:mm-ocr}}'s {{eq:different-artefacts}} becomes {{eq:reindex-asymmetry}}.
- {{ch:rag-structured}} supplies the reminder that metadata should be filtered,
  not embedded.

Looking forward: {{ch:mm-video-audio}} adds a time axis to everything here, and
{{ch:ev-rag}} is where retrieval evaluation is treated properly.

## 17. Exercises

1. Derive {{eq:centring-is-safe}}. Then say what centring *would* destroy if the
   offset were different for different items.
2. In `mixed-modality-index`, change the index to 90% images and 10% text. Does
   the raw bias remain? Does centring still land on the true make-up?
3. In the same listing, centre the collection but not the query. How much of the
   correction is left?
4. Implement rank fusion instead of centring and compare the two. Which one copes
   better when you change the modality offsets?
5. Derive {{eq:coverage-tradeoff}}. Use it to predict the caption's score on
   mentioned attributes at $c = 0.125$. Then check your prediction.
6. In `caption-versus-joint`, make the captioner cover the *most distinctive*
   attributes rather than random ones. How much smaller does the hybrid's gain
   become?
7. Use {{eq:multimodal-union}} to predict the hybrid's recall at $c = 0.25$.
   Explain the gap between your prediction and the measurement.
8. Take a multimodal index you have access to. For a hundred queries, log the
   modality mix of the top 20 results. Compare it with the index's make-up.

## 18. Interview Questions

1. What goes wrong when you put images and text in one vector index?
2. Why is that not a bug in the retriever?
3. What is per-modality centring, and why is it safe?
4. Why must you centre the query as well?
5. Caption-then-embed or joint embedding: which one loses more?
6. Why is a caption *better* on the attributes it mentions?
7. Is there a caption coverage that beats every other on both counts? Explain.
8. Why keep captions once you have embeddings?
9. When would you use visual page retrieval, and what does it cost?
10. Your images are never returned for text queries. What is wrong, and how do
    you find out?

## 19. Research Questions

1. {{eq:per-modality-centring}} removes a mean. Would full *whitening* per
   modality (also rescaling every direction to equal spread) be better? Does it
   damage the structure within a modality?
2. {{eq:multimodal-union}} assumes the two indexes fail independently. How
   correlated are caption failures and joint-embedding failures in practice? What
   does that do to the hybrid's value?
3. Captioners write what stands out. Can you train a captioner against a
   *retrieval* goal, so that its coverage follows what queries actually ask for?
4. Late interaction avoids {{eq:attribute-dilution}}, but costs storage. At what
   number of attributes per image does it become worth the cost?
5. The modality gap moves between training runs. Is there a normalisation that
   makes multimodal embeddings from different runs comparable?

## 20. Chapter Summary

**Put two modalities in one index, and modality becomes part of the ranking.** We
measured this in a 50/50 index where every set of relevant answers contained both
kinds. **83.4% of results were text.** Image recall was **0.149**, against text's
**0.418**. This is not a retriever bug and not a difference in content.
{{eq:modality-score-shift}} puts the two kinds of comparison on different scales,
and one sorted list treats them as one.

**Per-modality centring removes the bias rather than just reducing it.** The text
share lands at **49.6%**. The two recalls become equal, at **0.356 and 0.358**.
Image recall more than doubles. Text recall falls, and that is correct, because
text had been taking places it did not earn. {{eq:centring-is-safe}} is why the fix
is free. A direction that is the same for every item in a modality carries no
information about which item is relevant.

**Caption-then-embed and joint embedding fail in opposite directions.** On a
mentioned attribute, the caption scores **0.135** against **0.061**. On an omitted
one, it scores **0.006** against **0.062**. **One loses by omission, the other by
superposition.** The caption's advantage comes from {{eq:attribute-dilution}}, not
from quality. It was predicted at 2.0× and measured at 2.2×.

**You cannot tune the trade away.** Raising coverage lowers the score on mentioned
attributes steadily. At full coverage the caption *is* the joint embedding: 0.064
against 0.063. That is {{eq:coverage-tradeoff}}. **A captioner that describes
everything has rebuilt the dilution it was trying to avoid.** No setting wins on
both columns.

**So build both.** The two failures are close to independent. One depends on the
captioner's choices, the other on geometry. So {{eq:multimodal-union}} makes the
hybrid beat both at every coverage. It was predicted at 0.118 and measured at 0.110.

**And the caption's decisive advantage is not retrieval accuracy at all.** It is
text. You can search it word for word for an exact identifier. A person auditing a
result can read it. You can re-embed it after a model upgrade **without re-encoding
a single image** ({{eq:reindex-asymmetry}}). This is the same artefact argument
{{ch:mm-ocr}} made about the text layer, one layer higher up.

The chapter's working checklist is short:

- **Log the modality mix of your results.**
- Centre before ranking, or fuse by rank.
- Measure how much your captioner actually covers.
- Keep the words.

## 21. Further Reading

- {{cite:radford2021clip}} for the shared space this chapter works in, and
  {{cite:zhai2023siglip}} for the loss function most current image and text
  encoders use.
- {{cite:faysse2025colpali}} for visual document retrieval. Read it with
  {{cite:khattab2020colbert}}, which supplies the late-interaction machinery that
  lets it avoid {{eq:attribute-dilution}}, and also the storage bill that comes
  with it.
- {{cite:kim2022donut}} for the OCR-free route into the same problem.
- {{cite:cormack2009rrf}} for rank fusion. It is the alternative to centring, and
  often the safer one.
- Within the book: {{ch:emb-hybrid}} for fusion done properly,
  {{ch:emb-what-they-are}} for why the correction is safe, and
  {{ch:rag-structured}} for the reminder that metadata should be queried rather
  than embedded.
