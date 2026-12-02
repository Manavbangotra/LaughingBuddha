---
id: mm-ocr
number: 124
part: XIII
tier: full
status: draft
requires: [mm-cv-fundamentals, mm-vit, mm-segmentation, rag-ingestion,
           llm-structured-output]
provides: [ocr-stages, character-error-rate, field-error-amplification,
           silent-numeric-error, ocr-free-document-understanding,
           pipeline-versus-end-to-end, text-layer-as-artefact]
citations: [kim2022donut, huang2022layoutlmv3, mathew2021docvqa,
            wang2024qwen2vl, faysse2025colpali, ronneberger2015unet]
---

## 1. Learning Objectives

*OCR* stands for *optical character recognition*. It is the job of turning a picture of a page
into text a computer can work with. By the end of this chapter you will be able to:

- Describe the stages of an OCR pipeline (the chain of steps that turns a page image into data).
  You will also be able to say which stage fails on which kind of document.
- Derive **field-error amplification** and use it. A *field* is one piece of data you want from
  the page, such as an invoice number or an address. Field-error amplification is the rule that
  turns the quoted error rate per character into the error rate your system really sees per
  field.
- Tell **visible** OCR failures from **silent** ones. A visible failure looks wrong to a person or
  a simple check. A silent one looks perfectly fine but is wrong. You will be able to say which
  kind of validation (automatic checking) catches which.
- Compute the *crossover*: the point at which an end-to-end model beats a pipeline. An end-to-end
  model goes straight from the page image to the answer, with no separate text step. You will
  show that this crossover depends on *your fields*, not on the technologies.
- State what accuracy tables leave out. The two designs produce **different artefacts** (different
  kinds of output you can keep and reuse), not just different numbers.

## 2. Why This Matters

{{ch:rag-structured}} ended with an observation. A lot of the knowledge inside companies sits in
pages that are really pictures: scans, photos and image-only PDFs. This chapter is about how the
text comes out of those pictures. It is also about what it costs when the text comes out wrong.

**The central problem is a mismatch of units.** OCR accuracy is quoted per character. But nothing
later in the system uses single characters. An extraction pipeline (the part that pulls out the
data you need) wants a whole *field* exactly right. A field is many characters long. So
{{sec:9-practical-example}} measures what "99% accurate" turns into. A 6-character invoice code
comes out fully correct **0.946** of the time (about 95 times in 100). A 14-digit account number
comes out right **0.863** of the time. A 200-character paragraph comes out right only **0.138** of
the time, which is fewer than 14 times in 100.

**One number gives three very different realities.** And the conversion is *exponential*: each
extra character multiplies in another small chance of failure, so the damage grows fast with
length. That is why two statements are often both true about the same system: "our OCR is 99%
accurate" and "our extraction pipeline is unusable".

The second measurement is about which failures you can see. When a letter is corrupted, you
usually get something a human or a dictionary will flag. Numbers are the danger, and the result is
more subtle than the usual warning. **About a third** of corrupted numbers still pass a type
check. The other two thirds fail it, because the commonest mix-ups are `0`/`O`, `1`/`l` and
`5`/`S`. These swap a digit for a letter, and a format check (a rule like "this field must be all
digits") catches them. **The remaining third read cleanly as a different, wrong number**, and no
format check can touch them. In plain words: one in three broken numbers looks completely normal.

{{maturity:ESTABLISHED}} The OCR pipeline. {{maturity:MATURE}} OCR-free document understanding
({{cite:kim2022donut}}), and general VLMs reading pages directly ({{cite:wang2024qwen2vl}}). A
*VLM* is a vision-language model: a model that takes images and text in and produces text out.
These have changed the design question. It used to be *how do I improve OCR*. Now it is *do I
need OCR at all*.

## 3. Prerequisites

This chapter builds on four earlier chapters.

{{ch:rag-ingestion}} covers ingestion loss (what gets lost when documents are loaded into a
system) and reading order (the order in which you read blocks of text on a page). This chapter
supplies the character-level details that sit underneath that chapter's {{eq:ingestion-loss}}.

{{ch:mm-vit}} gives {{eq:patch-compression}}. That result decides whether small text can be read
by a vision tower at all. (A *vision tower* is the image-reading part of a model. It cuts the
image into small squares called patches.)

{{ch:mm-segmentation}} treats text detection as a segmentation problem, meaning a problem of
labelling which pixels belong to which thing.

{{ch:llm-structured-output}} shows how to get a cleanly parsed field out of a language model.

## 4. Intuitive Explanation

### The pipeline, and where each stage fails

```text
   image -> [detect] -> [recognise] -> [order] -> [layout] -> [extract]
              boxes       characters    reading    tables      fields
                                        sequence   forms
```

| Stage | Fails on |
|---|---|
| **detect** — find text regions | low contrast, handwriting, text on images, rotation |
| **recognise** — region to characters | unusual fonts, degraded scans, dense small print |
| **order** — sequence the regions | multi-column layouts, sidebars, footnotes |
| **layout** — group into structures | tables, forms, anything where 2D position is the meaning |
| **extract** — populate fields | everything above, compounded |

**The last row is the point.** Each stage's output is the next stage's input. So the errors pile
up on top of each other. And there is something worse. The recognise stage's error is *itself*
amplified by the length of the field before it even reaches the later stages. Think of a relay
race where every runner can drop the baton: the more runners, the lower the chance the baton
reaches the end.

### Why a character error rate is the wrong number

A field of $L$ characters is correct only if every single character is correct. Suppose each
character is wrong with a small chance. That chance is the *character error rate*, written
$\varepsilon$. Then the whole field survives with probability $(1-\varepsilon)^L$. In plain
words: you multiply the chance of getting one character right by itself, once for each character.

Take $\varepsilon = 0.01$. This is the "99% accurate" figure. At that rate, a 60-character field
is wrong **45%** of the time, almost half. The advertised number did not change. Only the length
did.

**So the first thing to do with any quoted OCR accuracy is to convert it into your own units.**
Use the real lengths of your fields. This usually turns a comfortable number into an
uncomfortable one. And it does so before you have built or trained anything.

### Visible and silent failures

Corrupt one letter in a name and you usually get something that is not a real word. A human
notices. A dictionary notices.

Corrupt one digit in an amount and you get **another amount**. It parses (the computer reads it
as a valid number). It passes the type check. It matches the regex (the text pattern that says
what a valid amount looks like). It is simply the wrong number, and nothing later in the system
can tell.

{{sec:9-practical-example}} splits this up precisely. The split changes where you should spend
your effort:

- **Two thirds** of corrupted numbers turn a digit into a letter, such as `0`→`O` or `5`→`S`. A
  format check catches these for free. **Do that first.**
- **One third** stay all digits. No format check helps with these. What helps is *redundancy*:
  extra information that OCR cannot corrupt in a consistent way. Examples are **check digits and
  cross-field arithmetic** (do the line items add up to the total?). Another is agreement between
  two independent extractions. A check digit is an extra digit computed from the others, so a
  wrong digit usually makes the sum fail.

**This explains a specific problem seen in real systems.** Picture a pipeline that reads financial
documents. On a spot-check (a quick look at a few results by hand) it looks excellent. The names
and addresses are visibly fine. The badly formed numbers were already rejected by the format
check. The numbers that are still wrong are exactly the ones that look right. And those numbers
are the whole reason the pipeline exists.

### Or: do not parse it at all

{{cite:kim2022donut}} asked whether the text layer is needed at all. The *text layer* is the
plain text that OCR produces from the page. Their idea: feed the page image straight into a model
and have it write out the structured answer directly. That means no OCR, no reading order and no
table rebuilding. And so none of the failures those steps bring. General VLMs now do the same
thing ({{cite:wang2024qwen2vl}}). {{cite:faysse2025colpali}} applies the same argument to
retrieval (finding the right document for a question).

{{sec:9-practical-example}} finds the crossover. The answer is a decision rule, not a single
winner. **For an 8-character field, the pipeline stays ahead up to a 0.96% character error rate.
For a 60-character field, it loses once the rate passes 0.13%.** That is seven times stricter. So
the crossover depends on *your fields*. One document can have short fields on one side of the
line and long fields on the other.

### The thing the accuracy table cannot show

Here is what usually decides the question. No benchmark reports it.

**The pipeline produces an artefact.** It leaves you a text layer. You can index it for search and
retrieval. You can cite it back to a place on the page. You can diff it (compare it line by line)
between versions of a document. A person who does not trust the extraction can search it. And you
can process it again later when your extraction rules change, without reading the images again.

**The end-to-end model produces an answer.** If you ask a second question, you pay for a second
full run of the model over the page.

So the two are not substitutes, even when they are equally accurate. **If you need the answer to
one known question, end-to-end is simpler. If you need a searchable, auditable collection of
documents (which is what most document systems really are), the text in the middle is the
product.** Its error rate is something to manage. It is not a reason to throw the design away. A
library is a good comparison: one librarian answering one question is fine, but if people will
keep asking questions for years, you want the books catalogued.

## 5. Formal Explanation

### 5.1 Character error rate

$$ \text{CER} = \frac{S + D + I}{N} $$ (eq:cer)

Here S, D and I count substitutions (wrong characters), deletions (missing characters) and
insertions (extra characters), measured against $N$ reference characters (the correct text). In
other words, it is the *edit distance* divided by the length. Edit distance is the smallest number
of single-character changes needed to turn one string into the other. Note two things. First, the
CER can be bigger than 1, because a very bad output can need more edits than there are characters.
Second, note what the CER does *not* tell you. It says nothing about *which* characters went
wrong. And OCR errors are far from evenly spread: some characters go wrong much more often than
others.

### 5.2 Field error amplification

$$ \Prob[\text{field correct}] = (1 - \varepsilon)^{L} \;\approx\; e^{-\varepsilon L} $$ (eq:field-error-amplification)

So the **effective** error rate at the field level is

$$ \varepsilon_{\text{field}} \approx \varepsilon L \quad \text{for small } \varepsilon L $$ (eq:effective-field-error)

**{{eq:effective-field-error}} is the conversion to memorise.** Multiply the quoted CER by the
length of your field. At $\varepsilon = 0.01$ and $L = 60$ that gives 0.6. The exact value is
$1 - 0.99^{60} = 0.453$. The quick rule overestimates for long fields, but it gets you the right
order of size in your head, in seconds.

### 5.3 Pipeline composition

$$ \Prob[\text{extraction correct}] = \underbrace{(1-\varepsilon)^L}_{\text{OCR}} \times \underbrace{p_{\text{layout}}}_{\text{located}} \times \underbrace{p_{\text{parse}}}_{\text{slotted}} $$ (eq:pipeline-composition)

This is a product of the success rates of each stage. It is {{ch:rag-failures}}'s
{{eq:stage-cascade}} in a new setting, and it has the same consequence. How much you gain by
improving one stage depends on the product of all the other stages. A stage that is already near
perfect gains you little if another stage is weak. So **find where the loss is before you try to
optimise**.

### 5.4 Silent errors

Split corruptions by whether they get past validation:

$$ \Prob[\text{silent}] = \Prob[\text{corrupted}] \cdot \Prob[\text{output still well-formed} \mid \text{corrupted}] $$ (eq:silent-numeric-error)

For a string of digits, "well-formed" means all digits. Suppose a fraction $\phi$ of the
confusions turn a digit into a letter. Then the silent share is $1 - \phi$.
{{sec:9-practical-example}} measures the silent share at **≈35%** for numeric fields, under a
realistic model of which characters get confused. For alphabetic fields with a dictionary check,
the silent share is **0%**.

**The undetectable third is where your validation effort belongs.** Format checks cannot reach it.

### 5.5 The end-to-end comparison

$$ \text{pipeline}(\varepsilon, L) = (1-\varepsilon)^L p_{\text{layout}} p_{\text{parse}}, \qquad \text{end-to-end} = p_{e2e} $$ (eq:e2e-comparison)

Set the two equal and solve for $\varepsilon$:

$$ \varepsilon^{*}(L) = 1 - \left(\frac{p_{e2e}}{p_{\text{layout}}p_{\text{parse}}}\right)^{1/L} $$ (eq:ocr-crossover)

**{{eq:ocr-crossover}} goes down as $L$ goes up.** So the longer the field, the lower the CER a
pipeline must reach to stay competitive. The measured values are **0.96% at $L=8$** and **0.13%
at $L=60$**.

### 5.6 What the comparison omits

Let $Q$ be the number of different questions asked of a document over its whole life. Let $C$ be
the cost of one full pass of the model over it:

$$ \text{cost}_{\text{pipeline}} = C_{\text{parse}} + Q\,c_{\text{query on text}}, \qquad \text{cost}_{\text{e2e}} = Q\,C $$ (eq:artefact-economics)

Here $c_{\text{query on text}} \lll C$: asking a question of text you already have is far, far
cheaper than a full model pass. **The pipeline amortises; the end-to-end model does not.**
*Amortise* means spreading a one-time cost over many uses, the way a bus pass gets cheaper per
trip the more you ride. And beyond cost, the text layer supports things the end-to-end design has
no equivalent for at all: citation, diffing, keyword search, and reprocessing under new extraction
rules.

$$ \boxed{\text{they produce different artefacts, not merely different accuracies}} $$ (eq:different-artefacts)

## 6. Mathematical Foundation

### 6.1 The conversion, worked

At $\varepsilon = 0.01$:

| $L$ | $(1-\varepsilon)^L$ | measured |
|---|---|---|
| 6 | $0.99^6 = 0.941$ | **0.946** |
| 8 | $0.99^8 = 0.923$ | **0.930** |
| 14 | $0.99^{14} = 0.869$ | **0.863** |
| 40 | $0.99^{40} = 0.669$ | **0.671** |
| 200 | $0.99^{200} = 0.134$ | **0.138** |

{{eq:field-error-amplification}} predicts every row to within a few thousandths. **This is not an
experimental finding that needs tuning. It is arithmetic.** So you can apply it to a vendor's
quoted number before you run any pilot (a small trial on your own data).

### 6.2 Inverting it: what CER do you need?

Now run the formula backwards. Pick a target field accuracy $\alpha$ (the share of fields you want
fully correct):

$$ \varepsilon \le 1 - \alpha^{1/L} $$ (eq:required-cer)

For $\alpha = 0.99$ on a 40-character field: $\varepsilon \le 1 - 0.99^{1/40} =
2.5 \times 10^{-4}$. **That is a quarter of one tenth of a per cent.** In plain words: at most
about one wrong character in every 4,000.

That is far below what general OCR achieves on real documents. And it is the honest reason
document pipelines have human review steps. The reason is not that the technology is young. It is
that {{eq:required-cer}} demands an error rate that simply is not available.

> **MATH NOTE:** {{eq:field-error-amplification}} assumes each character's error is independent
> of the others. That assumption flatters OCR in one way but not the other. Real errors are
> *correlated*: a damaged patch of the page produces a run of errors together. So the spread of
> results is wider than independent errors would suggest. Fields are more often either perfect or
> badly wrong, and less often wrong by just one character. This means the *average* prediction is
> roughly right, but the real *distribution* is more *bimodal* (it has two humps, "perfect" and
> "badly wrong") than the model says. For planning, the average is what you need. For designing a
> review queue, the two humps are good news, because the bad pages bunch together and are easier
> to find.

### 6.3 The crossover's shape

Differentiate {{eq:ocr-crossover}} for small $\varepsilon^*$:

$$ \varepsilon^{*}(L) \approx \frac{1}{L}\ln\frac{p_{\text{layout}}p_{\text{parse}}}{p_{e2e}} \;\propto\; \frac{1}{L} $$ (eq:crossover-inverse-length)

**The required CER falls as $1/L$.** In plain words: double the field length and you need to halve
the error rate. Measured: 0.96% at $L = 8$ and 0.13% at $L = 60$. That is a ratio of 7.4, against
a predicted $60/8 = 7.5$.

So a single document with an 8-character reference number and a 60-character address can really
want *different designs for different fields*. {{eq:crossover-inverse-length}} tells you exactly
where the line falls.

## 7. Internal Mechanics

```mermaid {#fig:ocr-architectures caption="Two architectures and what each leaves behind. The pipeline's errors compose (eq:pipeline-composition) and its OCR stage is amplified by field length; its compensation is the text layer, which is an asset the end-to-end path never creates (eq:different-artefacts). The hybrid is what most production systems converge on."}
flowchart TB
    IMG["page image"] --> DET["detect text regions"]
    DET --> REC["recognise characters<br/>CER e"]
    REC --> ORD["reading order"]
    ORD --> LAY["layout / tables"]
    LAY --> TXT[("TEXT LAYER<br/>indexable, citable,<br/>diffable, reusable")]
    TXT --> EXT["extract fields"]
    IMG --> E2E["end-to-end model<br/>reads the page"]
    E2E --> ANS["answer only"]
    EXT --> ANS2["answer"]
    TXT -.->|"amortises over<br/>many questions"| Q["further questions"]
    E2E -.->|"full inference<br/>per question"| Q
```

### 7.1 Detection is a segmentation problem

Finding text regions is the problem from {{ch:mm-segmentation}} with just one class: "text". It
brings that chapter's problems straight along. **Thin strokes are exactly what a coarse stride
erases.** (The *stride* is how far the model jumps between the positions it looks at; a coarse
stride skips more detail.) So a detector that shrinks the image a lot loses small print before
the recognition stage ever sees it.

This is also where {{ch:mm-vit}}'s {{eq:patch-compression}} bites when a VLM does the reading.
Suppose the text stroke is thin compared with the patch, and the step that turns each patch into
numbers squeezes it down. Then the characters are already gone when the image is turned into
tokens (the units the model works on).

### 7.2 Recognition, and why fonts matter more than they should

Recognition means predicting a sequence of characters from a cropped piece of the page. Its errors
group by how characters *look*, not by what they mean. The standard set of confusions is `0`/`O`,
`1`/`l`/`I`, `5`/`S`, `8`/`B` and `rn`/`m`. It is the same across different OCR engines, because it
comes from the shapes of the letters themselves.

**You can use that to your advantage.** If you know a field is numeric, you can restrict the
output alphabet to digits only. That removes the digit/letter mix-ups completely. These are the
two thirds of numeric errors that {{sec:9-practical-example}} shows a format check catches. Now
they are prevented *before* they are made, instead of caught after.

### 7.3 Where handwriting sits

Reading printed text is mostly solved for clean scans. Handwriting is not. The gap is much larger
than benchmarks suggest, because handwriting varies from writer to writer, not just from one type
of document to another. Every new writer is a slightly new problem.

The practical result: **a system that meets its accuracy target on printed forms will not meet it
on the handwritten fields of the same forms.** Those fields need one of three things: a separate
model, a much lower confidence threshold, or sending them to a human for review.

### 7.4 Confidence scores, and what they are worth

Most OCR engines give a confidence score for each character or word. It is the single most useful
signal for building a review queue. **But it is not calibrated.** A calibrated score of 0.9 would
be right 90% of the time; these scores do not promise that. So treat the score as a ranking, not
as a probability ({{ch:emb-similarity}}'s rule again).

The right way to use it: sort by confidence, review the bottom $k$%, and choose $k$ from a measured
precision/recall curve on a labelled sample. (*Precision* is how many of the flagged items were
really wrong; *recall* is how many of the wrong items you flagged.) The wrong way is a fixed
confidence threshold copied from a tutorial.

## 8. Implementation

```python {tier=A name=field-error-amplification}
"""OCR error rates are quoted per character. Nothing downstream consumes characters.

A vendor reports 99% character accuracy and it sounds close to solved. The unit is
the problem: no downstream step cares about characters. An extraction pipeline
cares whether a FIELD came out exactly right, and a field is many characters, so
the per-field error compounds (eq:field-error-amplification).

Worse, the errors are not equally visible. A wrong letter in a name is obvious to
a human reader. A wrong digit in an amount produces a different, perfectly
well-formed number, and nothing downstream can tell (eq:silent-numeric-error).

This listing simulates character-level noise and measures what it does at the
field level, separating the visible failures from the silent ones.
"""
import numpy as np

rng = np.random.default_rng(71)

N_TRIAL = 20000
DIGITS = "0123456789"
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

# Characters OCR actually confuses, rather than uniformly random substitutions.
CONFUSABLE = {"0": "O", "O": "0", "1": "l", "l": "1", "5": "S", "S": "5",
              "8": "B", "B": "8", "2": "Z", "Z": "2", "6": "G", "G": "6",
              "rn": "m"}


def corrupt(s, cer):
    """Apply per-character errors at rate `cer`, preferring realistic
    confusions where one exists."""
    out = []
    for ch in s:
        if rng.random() < cer:
            if ch in CONFUSABLE and len(CONFUSABLE[ch]) == 1:
                out.append(CONFUSABLE[ch])
            else:
                pool = DIGITS if ch.isdigit() else ALPHA
                out.append(pool[int(rng.integers(0, len(pool)))])
        else:
            out.append(ch)
    return "".join(out)


def make_field(kind, length):
    if kind == "numeric":
        return "".join(DIGITS[int(rng.integers(0, 10))] for _ in range(length))
    return "".join(ALPHA[int(rng.integers(0, len(ALPHA)))] for _ in range(length))


FIELDS = [("invoice code", "alpha", 6),
          ("amount", "numeric", 8),
          ("account number", "numeric", 14),
          ("name and address line", "alpha", 40),
          ("paragraph", "alpha", 200)]

print(f"{'field':<24}{'chars':>7}" + "".join(f"{'CER ' + str(c):>12}"
                                             for c in (0.001, 0.005, 0.01, 0.05)))
print(f"{'':<24}{'':>7}" + "".join(f"{'exact %':>12}" for _ in range(4)))
print("-" * 79)

table = {}
for name, kind, L in FIELDS:
    row = []
    for cer in (0.001, 0.005, 0.01, 0.05):
        ok = 0
        for _ in range(N_TRIAL // 4):
            s = make_field(kind, L)
            ok += int(corrupt(s, cer) == s)
        row.append(ok / (N_TRIAL // 4))
    table[name] = row
    print(f"{name:<24}{L:>7}" + "".join(f"{v:>12.3f}" for v in row))

print(f"\n\nSILENT vs VISIBLE failures at CER = 0.01\n")
print(f"{'field':<24}{'wrong':>9}{'still parses':>15}{'silent share':>15}")
print("-" * 63)
for name, kind, L in FIELDS:
    wrong = silent = 0
    for _ in range(N_TRIAL // 4):
        s = make_field(kind, L)
        t = corrupt(s, 0.01)
        if t != s:
            wrong += 1
            # A numeric field that is still all digits parses fine and is wrong.
            if kind == "numeric" and t.isdigit():
                silent += 1
    n = N_TRIAL // 4
    share = silent / wrong if wrong else 0.0
    print(f"{name:<24}{wrong / n:>9.3f}{silent / n:>15.3f}{share:>15.1%}")

acct = table["account number"][2]
para = table["paragraph"][2]
print(f"""
Read the top table across the CER = 0.01 column, which is the "99% accurate"
figure a vendor would quote. A six-character invoice code survives it
{table['invoice code'][2]:.3f} of the time. A fourteen-digit account number
survives {acct:.3f} of the time. A two-hundred-character paragraph survives
{para:.3f} of the time.

That spread comes from one equation and no modelling assumptions:
eq:field-error-amplification says a field of L characters survives with
probability (1 - CER)^L, so the per-field error rate grows with field length
while the advertised number stays fixed. 99% per character is about 86% per
account number and 14% per paragraph. The metric and the requirement are
denominated in different units, and the conversion is exponential.

This is why "our OCR is 99% accurate" and "our extraction pipeline is unusable"
are routinely both true, and why the argument about it goes nowhere: the two
sides are quoting the same system in different units.

The second table asks a different question -- not how often a field is wrong, but
how often being wrong is DETECTABLE. Alphabetic fields corrupt into things a
human or a dictionary can flag. Numeric fields are the interesting case, and the
answer is more nuanced than "you cannot tell".

About a third of numeric corruptions here survive a type check
(eq:silent-numeric-error): {table['account number'][2]:.3f} exact for the account
number, with roughly 35% of its failures still being all-digits and therefore
parsing cleanly as a different, wrong number. The other two thirds cross the
digit/letter boundary -- 0 to O, 1 to l, 5 to S -- and a format check catches
them.

That splits the validation problem into two halves with different answers. The
two thirds that break the format are cheap to catch: a regex, a type cast, a
length check. Do that first, because it is nearly free and it removes most of the
error mass.

The remaining third is the dangerous part and no amount of format validation
touches it, because every corruption of a digit string into another digit string
is a well-formed value. What works there is redundancy OCR cannot corrupt
consistently: check digits, cross-field arithmetic -- do the line items sum to the
stated total? -- and agreement between two independent extractions.

Which explains a specific production pathology. A pipeline reading financial
documents looks excellent on a spot-check, because the names and addresses are
visibly fine and the malformed numbers were already rejected. The numbers that
remain wrong are exactly the ones that look right, and they are the reason anyone
built the pipeline.""")
```

The first listing puts a price on the pipeline's biggest error. The second asks whether you should
have a pipeline at all.

```python {tier=A name=pipeline-versus-end-to-end}
"""Parse the document, or look at it? The crossover, and what the table omits.

Two architectures answer a question about a document image.

  PIPELINE     OCR -> text -> layout -> extract. Errors compound along the chain
               (eq:pipeline-composition), and the OCR stage's error is amplified
               by field length (eq:field-error-amplification).

  END-TO-END   a model reads the page image and emits the answer
               (cite:kim2022donut, cite:wang2024qwen2vl). One error rate, no
               amplification, and no intermediate artefact.

The pipeline's disadvantage is compounding; its advantage is that every stage
produces something you can inspect, index, cite and diff. This listing finds where
the accuracy crossover sits, and then prices the thing accuracy does not capture.
"""
import numpy as np

CERS = (0.002, 0.005, 0.01, 0.02, 0.05)
FIELD_LENS = (8, 20, 60)
P_LAYOUT = 0.97          # the field is located correctly on the page
P_PARSE = 0.98           # the located text is parsed into the right slot
E2E = 0.88               # end-to-end accuracy, independent of field length


def pipeline(cer, length):
    """eq:pipeline-composition: every stage must succeed."""
    p_ocr = (1.0 - cer) ** length
    return p_ocr * P_LAYOUT * P_PARSE


print(f"pipeline stages: OCR (length-dependent) x layout {P_LAYOUT} "
      f"x parse {P_PARSE}")
print(f"end-to-end model: flat {E2E}, no length dependence\n")
print(f"{'field chars':>12}{'':>3}" + "".join(f"{'CER ' + str(c):>11}"
                                              for c in CERS) + f"{'e2e wins at':>14}")
print("-" * 84)

cross = {}
for L in FIELD_LENS:
    vals = [pipeline(c, L) for c in CERS]
    # The CER at which the pipeline falls below the end-to-end model
    # (eq:ocr-crossover), found by bisection.
    lo, hi = 0.0, 0.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if pipeline(mid, L) > E2E:
            lo = mid
        else:
            hi = mid
    cross[L] = hi
    print(f"{L:>12}{'':>3}" + "".join(f"{v:>11.3f}" for v in vals)
          + f"{hi:>14.4f}")

print(f"""
Read a row across and the pipeline's problem is visible: its accuracy falls with
CER, and how fast depends on the field length, because eq:field-error-amplification
sits inside eq:pipeline-composition. The end-to-end model has no such term -- its
{E2E} does not care how long the field is.

The last column is the decision boundary. For an 8-character field the pipeline
stays ahead until the OCR character error rate reaches {cross[8]:.2%}, which is
comfortable: a decent engine on clean print is well inside that. For a
60-character field the pipeline loses at {cross[60]:.2%} -- an error rate that is
hard to achieve on anything but pristine scans, and a factor of
{cross[8]/cross[60]:.0f} tighter than the requirement for the short field.

So the crossover is not a property of the two technologies. It is a property of
YOUR FIELDS. Short, structured fields favour the pipeline; long free-text fields
favour reading the page directly, and the same system can be on both sides of the
line for different fields on the same document.

That is the useful form of the answer, and it is also why the question "is OCR
obsolete?" has no answer. Ask instead: how long are the fields I need, and what is
my measured CER on MY documents -- not on the vendor's benchmark, which is
almost certainly cleaner.

Now the part this table cannot show, and it is usually the deciding factor.

The pipeline produces an intermediate artefact: a text layer. That text can be
indexed for retrieval (ch:rag-ingestion), cited back to a location on the page,
diffed between two versions of a document, searched by a human who does not trust
the extraction, and re-processed later when the extraction logic changes without
re-reading the images. The end-to-end model produces an answer and nothing else.
Ask it a second question and you pay for a second full inference over the page.

So the two architectures are not substitutes even where their accuracy matches.
They produce different things. If what you need is an answer to one known
question, the end-to-end model is often better and simpler. If what you need is a
searchable, auditable corpus -- which is what almost every document system
actually needs -- the pipeline's intermediate text is the product, and its
accuracy is a property to manage rather than a reason to abandon it.

The hybrid follows from that and is what most serious systems converge on: run
the pipeline to produce the text layer, and use a vision model for the fields the
pipeline is measurably bad at -- which eq:field-error-amplification tells you in
advance are the long ones, and ch:mm-layout tells you are the ones inside tables.""")
```

## 9. Practical Example

**One accuracy figure, three different systems.** At the "99% accurate" character error rate, a
6-character invoice code comes out right **0.946** of the time. A 14-digit account number comes
out right **0.863** of the time. A 40-character address line manages **0.671**, about two times in
three. A 200-character paragraph manages only **0.138**.

{{eq:field-error-amplification}} predicts every one of those to within a few thousandths: 0.941,
0.869, 0.669 and 0.134. **This is arithmetic, not an experimental finding.** So you can apply it to
a vendor's quoted number before any pilot starts. And {{eq:required-cer}} runs it backwards: 99%
accuracy on a 40-character field demands a CER of $2.5 \times 10^{-4}$. That is why document
pipelines have human review steps.

**The visible/silent split changes where your validation effort goes.** At CER 0.01, the account
number is wrong **12.5%** of the time, about one time in eight. Only **35%** of those failures are
silent. The other 65% swap a digit for a letter (`0`→`O`, `5`→`S`), and a format check catches
them at no cost.

> **IMPORTANT:** That leaves a third of numeric errors that **no format check can reach**. Any
> corruption that turns a digit string into another digit string still gives a well-formed value.
> Those errors need redundancy that OCR cannot corrupt in a consistent way: check digits,
> cross-field arithmetic, or two independent extractions that agree. **And they cause the problem
> worth naming.** A financial pipeline looks excellent on a spot-check, because the names are
> visibly fine and the badly formed numbers were already rejected. What remains wrong is exactly
> what looks right.

**The end-to-end crossover depends on your fields.** The pipeline stays ahead up to a CER of
**0.96% for an 8-character field**, but only up to **0.13% for a 60-character field**. That is a
factor of **7.4**, against {{eq:crossover-inverse-length}}'s predicted $60/8 = 7.5$.

**So the question "is OCR obsolete?" has no single answer.** The same document can want a
pipeline for its reference number and a vision model for its free-text description.
{{eq:ocr-crossover}} tells you where the line falls once you supply two numbers you can measure.
The first is your field lengths. The second is your CER *on your own documents*, not on a vendor's
benchmark.

**And the accuracy table leaves out the deciding factor.** The pipeline leaves a text layer. You
can index it, cite it, diff it, search it, and process it again when your extraction rules change.
The end-to-end model leaves an answer, and a second question costs a second full model run
({{eq:artefact-economics}}).

**They are not substitutes, even at equal accuracy** ({{eq:different-artefacts}}). For one known
question, end-to-end is simpler. For a searchable, auditable collection of documents (which is
what most document systems really are), the text in the middle *is* the product.

## 10. Production Considerations

**Convert the quoted CER into field accuracy before you believe it**
({{eq:effective-field-error}}). It takes one multiplication, and it changes most conversations
with vendors.

**Measure CER on your own documents.** Benchmark pages are cleaner than real scans, every time.

**Restrict the output alphabet for each field.** A numeric field read by a digits-only decoder
cannot produce digit/letter mix-ups. Those mix-ups are two thirds of its errors.

**Add checksums and cross-field arithmetic** for the silent third. Format checks do not reach it.
(A *checksum* is a small extra value computed from the data, used to spot changes.)

**Never shrink the image so much that small text disappears.** {{ch:mm-vit}}'s
{{eq:patch-compression}} and {{ch:mm-segmentation}}'s erasure of thin structures both apply. Both
happen early, before anything you could fix later.

**Keep the text layer even if you also run a VLM.** It is the artefact
({{eq:different-artefacts}}). Making it again later means reading every page again.

**Use confidence as a ranking for a review queue, not as a calibrated probability.**

**Send handwriting down a separate route.** It will not meet a threshold set on printed text.

**Split the design by field length** ({{eq:ocr-crossover}}) instead of choosing one design for
the whole document.

## 11. Common Mistakes

**Quoting CER as though it were the accuracy of the whole system.** It is only the accuracy per
character.

**Believing a format check validates a number.** It catches only two thirds of the errors.

**Spot-checking a financial pipeline by reading the names.** The names are the part that fails
visibly; the numbers fail silently.

**Shrinking the page image before OCR.** Small print vanishes before recognition starts.

**Choosing one design for a document whose fields have very different lengths.**

**Throwing away the text layer** once a VLM is in the pipeline.

**Using a fixed confidence threshold** from a tutorial instead of an operating point you measured
on your own data.

## 12. Failure Modes

**Silent numeric corruption.** Symptom: none. The totals downstream are wrong and everything still
passes validation. Detect it with cross-field arithmetic and check digits.

**Long-field collapse.** Symptom: short fields extract well, but addresses and descriptions do
not. Cause: {{eq:field-error-amplification}}.

**Small-print erasure.** Symptom: footnotes, disclaimers and dense tables are missing entirely.
Cause: the image resolution was too low, which happens before recognition.

**Handwriting cliff.** Symptom: accuracy is fine on printed fields and poor on the handwritten
fields of the same form.

**Reading-order scramble.** Symptom: the extracted text reads well within short stretches but makes
no sense across columns. This is {{ch:rag-ingestion}}'s {{eq:naive-reading-order}}.

**Confidence miscalibration.** Symptom: a threshold tuned on one type of document sends the wrong
amount of work to review on another type.

**Artefact loss.** Symptom: a new extraction requirement means processing every page again from
the images, because nobody kept the text.

## 13. Alternatives

| Approach | Trades away | When it wins |
|---|---|---|
| classical OCR pipeline | long-field accuracy | short structured fields, and when you need the text layer |
| layout-aware encoder ({{cite:huang2022layoutlmv3}}) | needs OCR first | forms and receipts where 2D position is the meaning |
| OCR-free end-to-end ({{cite:kim2022donut}}) | the text artefact | one known extraction target, fixed schema |
| general VLM ({{cite:wang2024qwen2vl}}) | cost, throughput, the artefact | varied ad-hoc questions, no training budget |
| visual retrieval ({{cite:faysse2025colpali}}) | text availability | retrieval over scanned corpora |
| human review | throughput, cost | the tail that {{eq:required-cer}} says is unreachable |

**The last row is not an admission of failure.** {{eq:required-cer}} shows that 99% field accuracy
on long fields needs a CER below what general OCR achieves. So a review step is the *correct*
design, not a stopgap. The engineering question is how to send as little work as possible to it.

## 14. Evaluation

**Report accuracy per field, not CER.** CER measures one component. Nothing in your system uses it
directly.

**Report accuracy for each type of field**, and keep numeric and alphabetic fields apart.
{{eq:silent-numeric-error}} shows they are different problems.

**Measure the silent-error rate directly** by comparing numeric fields against the known correct
values (ground truth). Every other check is blind to it.

**Evaluate on your real mix of documents.** Include the poor scans and the handwritten fields, in
the proportions you really get.

**Report how much lands in the review queue** at your chosen confidence threshold. That is the
running cost, and it does not show up in any accuracy number.

**For end-to-end models, evaluate each type of question separately.** When one fails, there is no
text in the middle for you to inspect.

## 15. Advanced Concepts

**Constrained decoding as error prevention.** {{maturity:MATURE}} *Constrained decoding* means
limiting what the model is allowed to output. You can restrict the alphabet or apply a field
grammar (a set of rules for what a valid field looks like; see {{ch:llm-structured-output}}). This
removes whole classes of confusion *before* they happen. That is strictly better than catching
them afterwards.

**Cross-field consistency as free supervision.** {{maturity:MATURE}} Documents repeat information.
Line items add up to totals. Dates agree with each other. Check digits exist. That repetition is
the only handle you have on the silent third, and it usually goes unused.

**The text layer as the asset that lasts.** {{maturity:ESTABLISHED}} {{eq:artefact-economics}} says
the pipeline spreads its cost across many questions. In a collection of documents queried many
times over years, the text layer outlives every model that made it or used it. That is an argument
for producing it even where end-to-end accuracy is higher today.

**OCR-free is a claim about the interface, not only about accuracy.** {{maturity:EMERGING}}
{{cite:kim2022donut}}'s contribution is to show that the middle step (the text) is *optional*.
Whether you *want* it is {{eq:different-artefacts}}. That is a question about the whole system, not
about the model.

**Document understanding as the VLM benchmark that matters.** {{maturity:EMERGING}}
{{cite:mathew2021docvqa}} found that the hard questions are the ones that need the document's
*structure*, not just reading the words. That is why {{ch:mm-layout}} exists. It is also why
document VQA (visual question answering on documents) became the main test general VLMs are judged
on.

**And the error model is the part that does not transfer.** {{maturity:EMERGING}} Every number in
this chapter is an average rate over a whole collection. But an OCR error is not a random draw. It
piles up on the documents that were already hard: poor scans, unusual layouts, and less common
scripts (writing systems). So an accuracy figure for the whole collection describes the easy
majority. It says almost nothing about the small group of documents that cause the support
tickets. **A breakdown by type of document is the measurement worth having.** It is almost never
published, because you have to label the document types before you know where the errors are.

## 16. Connection to Previous Chapters

This chapter supplies the character-level details behind {{ch:rag-ingestion}}'s
{{eq:ingestion-loss}}. That chapter's reading-order problem is one of the pipeline stages here.
{{ch:mm-segmentation}}'s erasure of thin structures and {{ch:mm-vit}}'s {{eq:patch-compression}}
are both early causes of small-print failure. {{ch:rag-failures}}'s {{eq:stage-cascade}} is
{{eq:pipeline-composition}} in a different setting, with the same lesson: find the loss before you
optimise. {{ch:emb-similarity}}'s warning about calibration applies to OCR confidence scores.
Looking ahead: {{ch:mm-layout}} takes on the structural half of the problem, which this chapter's
character-level view cannot handle. {{ch:mm-vlms}} is where end-to-end reading becomes a general
skill.

## 17. Exercises

1. Use {{eq:field-error-amplification}} to compute field accuracy at CER 0.005 for field lengths
   10, 30 and 100. Check your answers against the listing.
2. Use {{eq:required-cer}} to find the CER needed for 99.9% accuracy on a 25-character field. Is
   that CER achievable?
3. In `field-error-amplification`, add a field type whose alphabet is digits only *and* whose
   corruptions always stay digits. What is the silent share?
4. Change the same listing so errors are correlated: once a character is corrupted, the next one is
   twice as likely to be corrupted. How does the spread of field accuracy change? Does the average
   move?
5. Derive {{eq:crossover-inverse-length}}. Check that it matches the measured ratio of 7.4.
6. In `pipeline-versus-end-to-end`, set `P_LAYOUT` to 0.85 (a hard layout). How far does the
   crossover move? Which stage now causes the most loss?
7. Use {{eq:artefact-economics}} to find how many questions per document make the pipeline cheaper,
   for costs you think are realistic.
8. Take a type of document you deal with. Measure the CER on twenty pages. List your field lengths.
   Then work out which fields belong on which side of {{eq:ocr-crossover}}.

## 18. Interview Questions

1. Why is character error rate the wrong metric for an extraction pipeline?
2. Convert 99% CER into field accuracy for a 40-character field.
3. Which OCR errors can a format check catch, and which can it not?
4. How would you validate an extracted account number?
5. When would you use an end-to-end document model instead of OCR?
6. What does a pipeline give you that an end-to-end model does not?
7. Your financial extraction looks fine on spot-checks, but the totals are wrong. What is going on?
8. What CER would you need for 99% accuracy on a 25-character field?
9. How should OCR confidence scores be used?
10. Why does handwriting break a system that works on printed forms?

## 19. Research Questions

1. {{eq:field-error-amplification}} assumes errors are independent, but real errors are
   correlated. What is the right model? Does it change how you should design the review queue?
2. The silent third cannot be caught by format checks. Could a learned detector spot "this digit
   string is unlikely in this context" better than check digits do?
3. {{eq:ocr-crossover}} assumes end-to-end accuracy does not depend on field length. Is that true?
   Or does it also get worse with longer fields, and if so, faster or slower than the pipeline?
4. Constrained decoding removes confusions between digits and letters. How much of the remaining
   error could grammars written for specific fields remove?
5. {{eq:different-artefacts}} argues the text layer has value beyond accuracy. Could an end-to-end
   model be made to produce a *grounded* text layer (text tied to positions on the page) as a side
   product? At what cost?

## 20. Chapter Summary

**OCR accuracy is quoted per character, and nothing later in the system uses characters.**
{{eq:field-error-amplification}} does the conversion. At the "99% accurate" rate, a 6-character
code comes out right **0.946** of the time. A 14-digit account number comes out right **0.863**
of the time. A 200-character paragraph comes out right only **0.138** of the time. The predictions
match the measurements to within a few thousandths, because this is arithmetic, not an
experimental finding.

**So "our OCR is 99% accurate" and "our pipeline is unusable" are often both true.**
{{eq:required-cer}} shows why arguing about it goes nowhere. 99% field accuracy on a 40-character
field needs a CER of $2.5 \times 10^{-4}$, and that is not available. **The human review step is
the correct design, not a stopgap.**

**Failures split into visible and silent, and the split is more useful than the usual warning.**
Two thirds of corrupted numbers turn a digit into a letter, and a format check catches them for
free. **The remaining third read cleanly as a different, wrong number.** These need redundancy:
check digits, cross-field arithmetic, or independent extractions that agree. That is the source of
the classic problem. A financial pipeline looks excellent on a spot-check, because the names are
visibly fine and the badly formed numbers were already rejected. **What remains wrong is exactly
what looks right.**

**The end-to-end crossover depends on your fields, not on the technologies.** The pipeline holds
up to a CER of **0.96% at 8 characters** and **0.13% at 60**. That is a factor of 7.4, against
{{eq:crossover-inverse-length}}'s predicted 7.5. The same document can want different designs for
different fields.

**And the accuracy comparison leaves out what usually decides it.** The pipeline leaves a **text
layer** that you can index, cite, diff, search and process again. The end-to-end model leaves an
answer, and a second question costs a second full model run ({{eq:artefact-economics}}). **They
produce different artefacts, not just different accuracies** ({{eq:different-artefacts}}). That is
why most systems end up with a hybrid. They keep the text layer, and they use a vision model for
the fields that {{eq:field-error-amplification}} warns, in advance, the pipeline will handle badly.

## 21. Further Reading

{{cite:kim2022donut}} for the OCR-free argument. Its contribution is showing that the text in the
middle is optional, which is a different claim from saying OCR-free is "better".
{{cite:huang2022layoutlmv3}} for handling text, 2D position and image patches together. This idea
is developed in {{ch:mm-layout}}.
{{cite:mathew2021docvqa}} for the finding that the hard questions about documents are about
structure, not about the text itself.
{{cite:wang2024qwen2vl}} for dynamic resolution (looking at an image at whatever size it really
is). This is what let general VLMs read dense pages at all.
{{cite:faysse2025colpali}} for the retrieval version of the same argument, and
{{ch:rag-structured}} for where it fits in a RAG system (a system that looks up documents and then
answers from them).
{{cite:ronneberger2015unet}} for text detection treated as segmentation, and
{{ch:mm-segmentation}} for why thin strokes are the hard case.
