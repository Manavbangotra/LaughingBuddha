---
id: part-14-intro
status: final
---

## What this part is for

{{part:12}} and {{part:13}} moved knowledge *outside* the weights. The weights
are the millions or billions of numbers inside the model that it learned during
training. Those two parts kept them fixed and gave the model extra information
from outside instead. This part is about changing the weights themselves. And it
opens with a chapter that argues you usually should not.

**The danger is that fine-tuning is the most over-prescribed fix in applied AI.**
*Fine-tuning* means training an existing model a little more, on your own data,
so its weights shift. People reach for it whenever a model is not doing what they
want. It is usually the wrong tool. Prompting (writing better instructions) is
cheaper. Retrieval (looking facts up and handing them to the model) suits facts
better. And often the real problem is that nobody has written down what "doing
what they want" actually means. Research papers do not help here. A paper about
fine-tuning fine-tunes by design. Nobody publishes "we tried prompting and it was
fine".

In plain words: fine-tuning is like surgery. It works, but you should rule out
the cheaper treatments first.

> **The rule for this part: every chapter must say what its technique does NOT
> fix.** {{ch:ft-when}} is a decision chapter, and its default answer is "no".
> {{ch:ft-sft}} says fine-tuning teaches format reliably but teaches facts
> unreliably. {{ch:ft-lora}} reports the trade it actually measured, not the
> eye-catching headline about how few parameters change. {{ch:ft-datasets}} says
> that choosing your data (curation) is a trade, and names what you give up.
> {{ch:ft-merging}} says that when two tasks conflict, there is a floor of damage
> no algorithm can get below.

## The organising idea

**A fine-tune moves weights. Every method here is a different answer to one
question: how far do the weights move, in which directions, and what does the
movement destroy?**

```text
   HOW MUCH MOVEMENT         WHAT IT BUYS               WHAT IT COSTS
   ───────────────────────   ────────────────────────   ────────────────────────
   129 none (prompt)         instant, reversible        a ceiling on behaviour
   130 all weights           maximum capability         forgetting, cost, copies
   131 a low-rank slice      cheap, composable          learns less (measured)
   132 + a quantised base    fits on one GPU            no speed-up, base binding
   133 (selection, not       coverage of the tail       accuracy on the head
        movement)
   134 (generation)          volume                     the tail, again
   135 preference-shaped     what you cannot write      a measurement ceiling
   136 stopped deliberately  a chosen exchange rate     target-task quality
   137 arithmetic on it      one model instead of two   quality on each task
```

Read the table one row at a time. Each row is a chapter. The left column says how
much of the model you change. The middle says what you get. The right says what
you pay.

The main thread is stated in {{ch:ft-when}} and comes back in
{{ch:ft-merging}}: **a fine-tune produces a weight DELTA, and that delta is an
object with structure.** The *delta* is simply the difference between the new
weights and the old ones: what the training changed. It has a rank
({{ch:ft-lora}}), meaning how many independent directions it really moves in. It
has a norm, meaning its overall size, and that size predicts how much damage it
does ({{ch:ft-training-config}}). It has a precision it belongs to, meaning the
number format it was trained in ({{ch:ft-qlora-peft}}). And you can add it, scale
it and subtract it like any other list of numbers ({{ch:ft-merging}}).

**The second thread is about measurement.** It surprised the authors of this part
three times. In {{ch:ft-datasets}}, the evaluation inherits the bias of how the
training data was selected. In {{ch:ft-synthetic}}, it inherits the beliefs of the
model that generated the data. In {{ch:ft-preference}}, it is capped by how often
the human annotators agree with each other. **In all three, the number you would
use to make a decision is corrupted by the same process that made the thing you
are measuring.** And in all three, the fix is to bring in something that process
did not produce.

In plain words: you cannot fairly mark your own homework with an answer key you
wrote yourself. You need a key from somewhere else.

## Eight things worth knowing before you start

**The headline about parameter count is about the wrong resource.**
{{ch:ft-qlora-peft}} breaks down the memory needed to fine-tune a 7B model (7
billion parameters). The total is **126 GB**. The weights are only 14 GB of that.
Everything the optimiser needs is **112 GB — 89%.** (The *optimiser* is the
algorithm that updates the weights, and it keeps extra numbers for every weight
it trains.) LoRA removes the optimiser's share. Quantisation (storing numbers in
fewer bits) shrinks the weights' share. The two combine well because they attack
different parts of the bill. **Neither one touches activations**, the in-between
values the model computes on each input. At 70B, those take 81.6 GB even with
checkpointing (a memory-saving trick), against 35 GB for the quantised weights.

**And PEFT is not a speed-up.** PEFT means *parameter-efficient fine-tuning*:
training only a small number of extra parameters. The trainable parameters fall
by 99.9%. But compute falls by only **33%**, and it can never fall by more than
1.5× however much you freeze. The reason is that the backward pass (the step
that works out how to change each weight) still has to travel back through every
frozen layer to reach the small adapter. So a ten-hour run becomes seven hours,
not ten minutes.

**Rank is a capacity limit, not a quality dial.** {{ch:ft-lora}} measures sharp
bends ("knees") in the error curve. Each one lands exactly at the task's
*intrinsic rank*, the true number of directions the task needs. For a rank-2
task the error drops from 0.4009 → **0.0013** as you go from
$r = 1 \to 2$. Below that wall, more training steps and more data cannot help.
**And you can measure the rank**: the effective rank of an unconstrained delta
came out as 2, 8 and 30, against true ranks of 2, 8 and 32.

In plain words: rank is the size of the bucket. If the task needs a bigger bucket,
pouring longer will not help.

**"Is LoRA as good as full fine-tuning?" has two answers that point opposite
ways.** As the rank went up, the error on the new task (task B) fell from 0.0890 →
0.0155. At the same time, the error on the old task (task A) rose from 0.1110 →
0.1421. Both changes tracked the size of the update, which grew from 1.100 →
1.398. **This is one mechanism seen twice**: a bigger change learns more and
forgets more. So the question you can actually decide is *how much new capability
do I need, and how much old capability must survive?*

**Allocation beats collection.** {{ch:ft-datasets}} shows 1,000 examples chosen
evenly across categories (*stratified*) scoring **0.639**. Against them, 30,000
randomly chosen examples score **0.630**. That is thirty times the data, and it
still loses. **But it is a trade**: on a test set shaped like real production
traffic, the ranking flips at every budget.

**A random split lies about clustered data.** If many examples are near-copies
of each other, a random train/test split puts copies on both sides. At a 50%
duplication rate the score was inflated by **+0.042**, compared with a clean
control at 0%. Removing near-copies by a similarity threshold
(*decontamination*) fails in *two* directions at once. It overcorrects past the
truth (+0.031 → −0.031), yet still leaves **50%** of the remaining test set
leaked.

**The dangerous part of a synthetic-data pipeline is the filter, not the loop.**
Synthetic data is data a model generates for training. {{ch:ft-synthetic}} ran
eight generations of a model training on its own output, at 4,000 examples per
round. **All 8 modes** (distinct kinds of example) **survived**. Then it added
the standard quality filter. That took the data down to **1 mode, with the rare
cases gone after a single generation**. The reason: a rare kind of example looks
"low quality" to the filter *because* it is rare.

**And forgetting has an exchange rate that collapses.**
{{ch:ft-training-config}} measures how much new-task gain you get per unit of
old-task damage. Along one run it goes **19.0 → 5.5 → 1.9 → 1.0 → 0.3 → 0.1**.
By step 12, the new task had gained 59.1% of its final total for only 14.6% of
the damage. The rest of the new-task gain cost the other 85%. **The usual
stopping rule takes that second, bad deal without anyone asking.**

In plain words: the first part of training is a bargain. The last part is very
expensive, and the default settings buy it anyway.

## What this part deliberately does not cover

**RLHF, the derivation of DPO, and reward modelling belong to {{part:9}}.** This
part covers their *practice*. That means where preference data comes from, what
annotator agreement does to your ability to measure anything, and why the data
format you choose depends on your annotators rather than on the training
objective.

**Quantisation theory belongs to {{part:15}}.** {{ch:ft-qlora-peft}} uses the
result and points ahead to it.

**Serving many adapters belongs to {{part:23}}.** This part stops once the
adapters are made.

**Evaluation infrastructure belongs to {{part:25}}.** Even so, three chapters
here add to it, because each found a way the standard measurement goes wrong.

## How to read it

{{ch:ft-when}} is the most important chapter. It is also the one most likely to
be skipped, because it argues against the thing you came here to do. Read it even
if you have already made up your mind.

{{ch:ft-lora}} and {{ch:ft-training-config}} are the theory backbone. The first
shows that weight movement is what you spend. The second puts a price on it.
Everything between them is a way of spending less, or spending it better.

{{ch:ft-datasets}}, {{ch:ft-synthetic}} and {{ch:ft-preference}} are the data
chapters. They share a pattern worth noticing on a second read. Each one finds a
measurement that is corrupted by the very process it measures. And each fix has
the same shape: **bring in something the process did not produce**. That might
be a provenance key (a record of where each example came from), an external
oracle (a trusted outside judge), or a calibration set labelled twice.

{{ch:ft-merging}} is the last chapter because it is what you do when the answer
is "two models". Knowing when that is the answer needs everything that comes
before it.
