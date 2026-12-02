---
id: fm-instruction-tuning
number: 84
part: IX
tier: full
status: draft
requires: [fm-pretraining, fm-what-they-are, nlp-contextual, dl-losses,
           mle-splits, fm-datasets]
provides: [instruction-tuning, instruction-format, task-mixture, template-diversity,
           held-out-task-generalisation, loss-masking, chat-template,
           demonstration-data, capability-interface-distinction]
citations: [wei2022flan, ouyang2022, brown2020, howard2018, touvron2023llama,
            hinton2015, lee2022dedup, gunasekar2023]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why a *base model* (a model straight out of pretraining) does not
   answer questions. Explain it from what the model was trained to do, not as an
   odd quirk.
2. State the goal that *instruction tuning* trains towards. Explain how *loss
   masking* makes it differ from pretraining. (Instruction tuning is extra
   training on examples of requests and good answers. Loss masking means only
   some tokens count towards the error.)
3. Explain what {{cite:wei2022flan}} showed, and why the result that matters is
   doing well on a whole *type of task* the model never trained on.
4. Implement a *chat template* (the exact text format a conversation is written
   in). Explain why the format is a binding contract, not just a habit.
5. Explain why the quality of instruction data matters more than its quantity,
   and say what evidence that claim rests on.
6. Tell apart *capability* (what the model can do) from *interface* (how you ask
   it), and say which stage of training supplies each.
7. Design an instruction dataset, and judge it on the right measure.

## 2. Why This Matters

**This stage is why models are usable at all.**
{{ch:fm-what-they-are}} worked out the ratio. Instruction tuning uses roughly one
part in forty thousand of the compute that pretraining uses
{{eq:stage-compute-ratio}}. Yet it produces most of the difference a user notices
between a base model and a finished product. Almost nothing else in machine
learning gives you that much effect for so little effort. In plain words: it is
like a few minutes of coaching that turns a well-read person into a helpful one.

**It is the clearest proof in the book that capability and interface are
separate things.** The base model can already do the tasks.
{{cite:brown2020}}'s *few-shot* results (where you show the model a few examples
in the prompt) prove that. What the base model cannot do is *recognise a request
as a request*. Instruction tuning teaches only that second thing. And that second
thing is what was missing.

**And the practical advice is unusually easy to act on.** Pretraining is
something almost nobody does. Instruction tuning, by contrast, is within reach of
a small team. It needs thousands of examples, not trillions of tokens. It needs
GPU-hours, not GPU-months. Most teams that *fine-tune* a model (train it a little
more on their own data) are doing this, whether or not they call it that. And
most of them make the same three mistakes, which {{sec:11-common-mistakes}} lists.

**The format is a contract with sharp edges.** Suppose the chat template used in
training differs from the one used when the model is serving users. You get a
model that is slightly worse, in a way you cannot fix by training, and nothing
reports an error. This is the *train/serve skew* of {{ch:mle-pipelines}}: a
mismatch between how data looks in training and in use. Here it appears in a form
that catches even people who have never made that mistake before.

## 3. Prerequisites

You will need a few ideas from earlier chapters.

{{ch:fm-pretraining}} gives the base model this stage starts from, and the
*causal objective* (predict the next token) that it reuses.
{{ch:fm-what-they-are}} gives the training pipeline and
{{eq:adaptation-information-ratio}}, which sets a limit on what this stage can
achieve. {{ch:nlp-contextual}} covers fine-tuning versus using a model's features
as they are, and covers *catastrophic forgetting* (a model losing old skills when
trained on something new). {{ch:dl-losses}} covers *cross-entropy* (the standard
measure of prediction error) and masked loss terms. {{ch:mle-splits}} covers
evaluating on held-out data, which takes on a new meaning here.
{{ch:fm-datasets}} covers data quality and contamination. Both come back here at
a smaller scale.

## 4. Intuitive Explanation

Ask a base model "What is the capital of France?" and it may answer. It may also
produce:

> What is the capital of Germany? What is the capital of Italy?

or

> — Geography Quiz, Chapter 3. Answers on page 47.

**Neither is a failure.** Both are likely ways that string continues in text from
the web. And the model was trained to produce likely continuations. It has the
knowledge. It does not have the behaviour.

The fix is almost embarrassingly simple. Collect examples of instructions paired
with good responses. Then keep training with the same next-token goal on those
pairs. The model learns that text of this shape is followed by text of that shape.

**Why it works is not obvious in advance.** You might expect it to teach just the
specific tasks in your dataset. {{cite:wei2022flan}} found something stronger.
Train on a mix of many task *types*, and the model gets better at task types it
never saw at all. So the model is not learning the tasks. It is learning that an
instruction should be followed. And that lesson carries over to new tasks.

> NOTE: This is the difference between capability and interface. It is the single
> most useful idea in the chapter. Instruction tuning does not add knowledge.
> {{eq:adaptation-information-ratio}} says it cannot, since it uses eight orders
> of magnitude (a hundred million times) less data than pretraining. It changes
> which of the model's *existing* behaviours are likely. That is why it is so
> cheap and so effective at the same time.

**Two details do most of the work in practice.**

**Loss masking.** In pretraining, every token counts towards the loss. Here you
usually want the loss only on the *response*. You are teaching the model to
produce responses, not to produce instructions. Getting this wrong is a common
bug, and a quiet one.

**Template diversity.** If every training example says "Question: ... Answer:
...", the model learns that exact format, not the general behaviour. Varying the
wording is what makes the learned behaviour hold up however a user actually
writes.

**The mental model:** instruction tuning is a small, precisely aimed shift of
probability. It moves the model away from *continuing* text and towards
*answering* it. Here is where this breaks down. Because the shift is small, it can
be undone or overpowered. A strange enough prompt can reach past it to the base
model underneath. That is the mechanism behind much of {{part:26}}.

An analogy: a shop assistant who has been trained to greet customers. The training
did not teach them about the products; they already knew those. It taught them to
respond to a question with help. But under enough pressure, old habits can come
back.

## 5. Formal Explanation

### 5.1 The objective

An instruction dataset is a set of pairs $(\vec{x}, \vec{y})$: an instruction and
its response. The goal is the causal loss of {{ch:fm-pretraining}}, counted only
on the response tokens:

$$
\Loss_{\text{IT}} = -\sum_{(\vec{x},\vec{y})\in\Data}\ \sum_{t=1}^{|\vec{y}|}
 \log P_\theta\big(y_t \given \vec{x},\ y_{<t}\big)
$$ (eq:instruction-tuning-loss)

**Compare this with {{eq:clm-loss}}.** The formula has exactly the same shape.
The only change is that the sum runs over response tokens only. The model reads
the instruction as context (it is *conditioned on*), but is never asked to predict
it.

### 5.2 Loss masking

In code, you join the instruction and response into one sequence. A *mask* (a
list of 1s and 0s) picks which positions count:

$$
\Loss = -\frac{\sum_{t} m_t \log P_\theta(z_t \given z_{<t})}{\sum_t m_t},
\qquad
m_t = \Ind[\,t \in \text{response}\,]
$$ (eq:loss-masking)

**Whether to mask is a design choice, not a formality.** Masking the instruction
puts all the model's learning effort into producing responses. Not masking, which
means training on the full sequence, also teaches what instructions look like.
That is useless if users write the instructions. It is a little useful if the
model will ever need to write instructions itself.

The common failure is masking in the wrong place. This is an *off-by-one* error:
the mask includes the last instruction token, or leaves out the first response
token. Neither one raises an error. Both make quality slightly worse. That is the
worst kind of bug, because nothing tells you it is there.

### 5.3 The template as a contract

Models are trained with one specific way of writing a conversation as text (a
*serialisation*). It uses special tokens to mark who is speaking, a fixed order,
and a fixed place for the *system message* (the standing instructions):

$$
z = \texttt{[SYS]}\,s\,\texttt{[/SYS]}\ \texttt{[INST]}\,x\,\texttt{[/INST]}\ y
$$ (eq:chat-template)

> WARNING: The template used when serving must match the template used in
> training **exactly**: the same special tokens, the same spaces and line breaks,
> the same order. A mismatch does not cause an error. Instead, the model sees text
> of a kind it was not tuned on. It then behaves like a model that is only partly
> instruction-tuned: mostly fine, but sometimes slipping back into just continuing
> the text. Teams lose days to this. The symptom is "the model got worse after we
> changed the serving code".

### 5.4 What {{cite:wei2022flan}} established

The main contribution is how the experiment was designed. You group tasks into
*clusters* by type: sentiment, natural language inference (deciding whether one
sentence follows from another), summarisation, and so on. You train on every
cluster but one. Then you test on the cluster you left out.

$$
\text{train on } \bigcup_{c \neq c^*} \Data_c,
\qquad
\text{evaluate on } \Data_{c^*}
$$ (eq:held-out-cluster)

**Performance on the left-out cluster improves.** The model saw no example of
that task type. So it cannot have learned the task. It must have learned something
that carries over: how to follow instructions. In plain words: it is like a
student who has never seen a chemistry exam, but has learned from other subjects
how to read a question and answer what is asked.

Two further findings matter:

- **More task clusters help**, with diminishing returns. The variety of task
  *types* matters more than the number of examples.
- **The effect needs scale.** In small models, instruction tuning can *hurt*
  performance on the left-out tasks. The likely reason is that a small model has
  limited room, and room spent on format is taken from skill. This is a real
  interaction between size and method. It is why the technique arrived when it
  did, once models were big enough.

### 5.5 Where the data comes from

There are four sources, each with different costs and benefits:

{#tbl:instruction-data-sources caption="Sources of instruction data. The first is the highest quality and least scalable; the third dominates open practice and inherits the teacher's flaws along with its strengths."}

| Source | Cost | Quality | Scale | Main risk |
|---|---|---|---|---|
| Human-written demonstrations | very high | highest | thousands | cost, annotator drift |
| Converted existing datasets | low | mixed | millions | templated, unnatural phrasing |
| Distilled from a stronger model | low | good | millions | inherits teacher errors; licensing |
| Self-generated with filtering | very low | variable | unbounded | drift, narrowing |

{{cite:ouyang2022}} used human-written examples for its first stage.
{{cite:wei2022flan}} converted existing datasets using templates. Most open
instruction-tuned models use the third source. That is {{cite:hinton2015}}'s
*distillation* (a small model learning from a bigger "teacher" model), applied to
behaviour rather than to raw output scores (*logits*).
{{ch:fm-distillation}} covers this properly.

## 6. Mathematical Foundation

### 6.1 Why the format is learnable from few examples

Instruction tuning changes behaviour with $10^3$–$10^5$ examples. Pretraining
uses $10^{12}$ tokens. {{eq:adaptation-information-ratio}} says so little data
cannot install new skills. So why does it change behaviour so reliably?

Think about the model's spread of probability over the ways a prompt $\vec{x}$
could continue. After pretraining, this is $P_{\text{base}}(\cdot\given\vec{x})$.
It is a *mixture*: a blend of the different ways such text continues in the
training data:

$$
P_{\text{base}}(\vec{y}\given\vec{x})
 = \sum_{m} \pi_m\, P_m(\vec{y}\given\vec{x})
$$ (eq:continuation-mixture)

Here $m$ labels the *modes*, the different kinds of continuation: answering,
carrying on with more questions, quoting a page footer, and so on. **All the modes
already exist.** What instruction tuning changes is $\pi$, the weights that say
how likely each mode is.

Changing the weights of a mixture takes far less information than learning the
parts of the mixture. Formally, suppose the answering mode $P_{m^*}$ is already
well learned. Then moving $\pi_{m^*}$ from 0.1 to 0.9 is a change in very few
directions. That is why a dataset eight orders of magnitude smaller than
pretraining can do it. In plain words: the model already knows how to answer;
tuning just turns up the volume on that habit and turns down the others.

$\square$

**This also predicts how it fails.** If a mode is not in the base model, because
the model simply lacks that skill, no re-weighting can produce it. That is
{{eq:adaptation-information-ratio}} again, seen from another direction.

### 6.2 The effect of loss masking on gradient allocation

Say a sequence has $n_x$ instruction tokens and $n_y$ response tokens. Without
masking, the share of the *gradient signal* (the learning signal) spent on
modelling instructions is

$$
\frac{n_x}{n_x + n_y}
$$ (eq:unmasked-gradient-share)

In a typical instruction dataset, $n_x \approx n_y$, so that is about half.
**Masking doubles the effective learning rate on the thing you care about**, and
it costs nothing. That is why it is standard.

The exception is when instructions follow a fixed pattern and responses are long.
Then $n_x/(n_x+n_y)$ is small, and masking matters less. Measure the ratio in your
own data. It tells you how much the decision is worth.

### 6.3 Why template diversity is necessary

Suppose every training example uses the same template $T$. The model learns
$P(\vec{y}\given T(\vec{x}))$. When serving, a user writes $T'(\vec{x})$ instead.
How the model behaves then depends on how close $T'$ is to $T$, as the model sees
it.

Now train on $k$ different templates $\{T_1,\dots,T_k\}$. This instead teaches

$$
P\big(\vec{y}\given T_i(\vec{x})\big) \approx P\big(\vec{y}\given T_j(\vec{x})\big)
 \quad \forall i,j
$$ (eq:template-invariance)

That is an *invariance* (a rule that something should not change), rather than a
single *mapping* from one input to one output. The model learns that the response
should not depend on the wording. And an invariance learned from $k$ examples
carries over to a $(k{+}1)$th wording, in a way a single mapping does not.

$\square$

This is the same argument as *data augmentation* in {{ch:dl-regularization}}.
Show the same content in many surface forms, and the model learns the content
rather than the form. An analogy: if you only ever practise maths problems
written in one textbook's style, a differently worded exam question can throw
you. Practising many wordings teaches you the idea itself.

### 6.4 A worked accounting

Take a dataset of 50,000 instruction pairs. The average instruction has 60 tokens
and the average response has 180 tokens. The model has 7B (7 billion) parameters:

$$
\text{tokens} = 50{,}000 \times 240 = 1.2\times10^{7}
$$

$$
C = 6ND = 6\times 7\times10^9\times 1.2\times10^7 = 5.0\times10^{17}\ \text{FLOPs}
$$

Compare that with pretraining at $8.4\times10^{22}$ ({{ch:fm-what-they-are}}).
This is $6\times10^{-6}$ of it: six parts per million. Take one *accelerator* (a
chip built for this work, such as a GPU) running at $10^{15}$ FLOPs per second
and 45% utilisation (busy 45% of the time). It would take about **19 minutes.**
In plain words: the stage that makes a model usable costs less than a lunch break
of computer time.

**With masking, the useful share is $180/240 = 75\%$.** So without masking, 25% of
even that tiny budget would have gone to modelling instructions.

## 7. Internal Mechanics

```mermaid {#fig:instruction-tuning caption="Instruction tuning. The objective and the model are unchanged from pretraining; what changes is the data and the loss mask. The instruction is conditioned on, the response is predicted, and the boundary between them is where the common bugs live."}
graph TD
  A["base model<br/>from ch:fm-pretraining"] --> B["serialise with the chat template<br/>eq:chat-template"]
  C["instruction pairs<br/>(x, y)"] --> B
  B --> D["tokenize the FULL sequence"]
  D --> E["build the loss mask<br/>m_t = 1 on response tokens only"]
  E --> F["causal LM loss, masked<br/>eq:loss-masking"]
  F --> G["instruction-tuned model"]
  G -.->|"template must match<br/>EXACTLY at serving"| H["inference"]
  style E fill:#fde,stroke:#c69
  style H fill:#dfe,stroke:#5a5
```

**Why the mask boundary is easy to get wrong.** The template puts special tokens
between the instruction and the response. Whether those tokens belong to the
instruction or the response is a judgement call. The response's *first* token
must be predicted, because that is where the model decides to start answering. So
the mask must begin at or before it. If you leave it out, you teach the model
everything about continuing an answer and nothing about starting one.

**Catastrophic forgetting is real at this scale, but small.** Training on
$10^7$ tokens after $10^{12}$ moves the weights very little. So the model does not
usually forget things wholesale. The effect people actually see is narrower. The
model gets worse at *continuation-style* tasks, because that is exactly the
behaviour that was turned down. Whether you call that forgetting or the intended
effect depends on what you wanted.

**Mixing in pretraining data.** {{cite:ouyang2022}} mixes pretraining updates into
the alignment stage to limit *regression* (skills getting worse). The same trick
works here, and it is cheap. Mix a small share of pretraining batches in with the
instruction batches. It clearly reduces the regression, at almost no cost.

**Multi-turn conversations** use the same goal. The mask is 1 on every assistant
turn and 0 on every user turn. So you get one sequence with several masked
regions. This is where mask bugs multiply, because there are now many boundaries
instead of one.

## 8. Implementation

Here is the masking machinery, which is where the bugs live. The code checks it
rather than assuming it works.

```python {tier=A name=instruction-masking}
"""Chat template serialisation and loss masking, with the boundaries checked."""

IGNORE = -100          # the conventional "do not compute loss here" label

SPECIAL = {"<|system|>": 0, "<|user|>": 1, "<|assistant|>": 2, "<|end|>": 3}
WORDS = ["you", "are", "helpful", "what", "is", "the", "capital", "of",
         "france", "paris", "italy", "rome", "please", "explain", "briefly"]
VOCAB = list(SPECIAL) + WORDS
idx = {w: i for i, w in enumerate(VOCAB)}


def tokenize(text):
    return [idx[w] for w in text.split()]


def build_example(system, turns):
    """Serialise a conversation and build the loss mask in one pass.

    turns is a list of (user, assistant) pairs. The mask is 1 on assistant
    tokens INCLUDING the token that begins the response — that is where the
    model decides to start answering — and 0 everywhere else.
    """
    tokens, labels = [], []

    def emit(chunk, supervised):
        for t in chunk:
            tokens.append(t)
            labels.append(t if supervised else IGNORE)

    emit([idx["<|system|>"]], False)
    emit(tokenize(system), False)
    emit([idx["<|end|>"]], False)

    for user, assistant in turns:
        emit([idx["<|user|>"]], False)
        emit(tokenize(user), False)
        emit([idx["<|end|>"]], False)
        # The assistant marker is NOT supervised — the template supplies it —
        # but everything from the first content token onward is.
        emit([idx["<|assistant|>"]], False)
        emit(tokenize(assistant), True)
        emit([idx["<|end|>"]], True)      # the model must learn to stop

    return tokens, labels


tokens, labels = build_example(
    "you are helpful",
    [("what is the capital of france", "paris"),
     ("what is the capital of italy", "rome")])

print(f"{'pos':>4} {'token':<15} {'label':<15} supervised")
for i, (t, l) in enumerate(zip(tokens, labels)):
    lab = "IGNORE" if l == IGNORE else VOCAB[l]
    print(f"{i:>4} {VOCAB[t]:<15} {lab:<15} {'yes' if l != IGNORE else ''}")

n_sup = sum(1 for l in labels if l != IGNORE)
print(f"\nsupervised {n_sup} of {len(labels)} positions "
      f"({n_sup / len(labels):.0%})")

# The checks that catch the two classic bugs.
first_response = tokens.index(idx["<|assistant|>"]) + 1
assert labels[first_response] != IGNORE, \
    "the first response token MUST be supervised — it is where answering starts"
assert labels[tokens.index(idx["<|user|>"]) + 1] == IGNORE, \
    "user content must NOT be supervised"

# Every assistant turn must be supervised, not just the first — the multi-turn
# bug is a mask that stops after the first response.
assistant_starts = [i for i, t in enumerate(tokens) if t == idx["<|assistant|>"]]
print(f"assistant turns: {len(assistant_starts)}")
for start in assistant_starts:
    assert labels[start + 1] != IGNORE, f"turn at {start} is not supervised"
print("all assistant turns supervised — the multi-turn mask bug would fail here")

# Equation (eq:unmasked-gradient-share): what masking is worth on this data.
n_instruction = sum(1 for l in labels if l == IGNORE)
print(f"\nwithout masking, {n_instruction / len(labels):.0%} of the gradient "
      f"would model INSTRUCTIONS rather than responses")
print(f"masking raises the useful share from "
      f"{n_sup / len(labels):.0%} to 100%")
print("(This toy has one-word answers, so the ratio is extreme. Real "
      "instruction data runs nearer half — measure it on your own data with "
      "equation eq:unmasked-gradient-share before deciding how much masking "
      "is worth.)")
```

Now the template-mismatch failure, the one that costs days:

```python {tier=A name=template-mismatch}
"""What a serving/training template mismatch actually does."""

TRAIN_TEMPLATE = "<|user|>\n{instruction}<|end|>\n<|assistant|>\n"

VARIANTS = {
    "exact match":        "<|user|>\n{instruction}<|end|>\n<|assistant|>\n",
    "missing newline":    "<|user|>{instruction}<|end|>\n<|assistant|>\n",
    "trailing space":     "<|user|>\n{instruction}<|end|>\n<|assistant|> ",
    "different marker":   "<|human|>\n{instruction}<|end|>\n<|assistant|>\n",
    "no special tokens":  "User: {instruction}\nAssistant: ",
    "system prepended":   "<|system|>\n<|end|>\n<|user|>\n{instruction}<|end|>\n<|assistant|>\n",
}

instruction = "what is the capital of france"
reference = TRAIN_TEMPLATE.format(instruction=instruction)


def char_diff(a, b):
    """Where the strings first diverge, and by how much."""
    n = min(len(a), len(b))
    first = next((i for i in range(n) if a[i] != b[i]), n)
    return first, abs(len(a) - len(b)) + sum(1 for i in range(first, n)
                                             if a[i] != b[i])


print(f"training template: {TRAIN_TEMPLATE!r}\n")
print(f"{'variant':<20} {'identical':>10} {'first diff':>11} {'chars differ':>13}")
for name, tmpl in VARIANTS.items():
    served = tmpl.format(instruction=instruction)
    same = served == reference
    pos, n = char_diff(reference, served)
    print(f"{name:<20} {str(same):>10} {(pos if not same else '-'):>11} "
          f"{(n if not same else 0):>13}")

print("""
Every row except the first is a different string from the one the model was
tuned on, and none of them raises an error anywhere. The model receives a
prompt from a distribution it was not trained on and behaves like a partially
instruction-tuned model: mostly fine, occasionally reverting to continuation.

Note how small some of the differences are. A missing newline is one character.
The reason this costs teams days is that the symptom — 'quality dropped after
we refactored the serving code' — points at everything except a whitespace
change in a template string.

The defence is mechanical, not vigilance: serialise with ONE function, import
it in both the training and the serving path, and assert on a golden string in
CI.""")

# The mechanical defence, demonstrated.
GOLDEN = "<|user|>\nwhat is the capital of france<|end|>\n<|assistant|>\n"


def serialise(instruction):
    """The single source of truth. Both paths must call this."""
    return TRAIN_TEMPLATE.format(instruction=instruction)


assert serialise(instruction) == GOLDEN, "template drifted from the golden string"
print(f"golden-string check passed: {serialise(instruction)!r}")
```

And here is the finding that makes instruction tuning worth doing, simulated:

```python {tier=A name=held-out-task-generalisation}
"""Held-out task clusters: does instruction tuning teach tasks, or following?"""
import numpy as np

rng = np.random.default_rng(0)

CLUSTERS = ["sentiment", "nli", "summarisation", "qa", "translation",
            "classification", "reasoning", "extraction"]
D = 32


def cluster_vector(name):
    r = np.random.default_rng(abs(hash(name)) % (2 ** 31))
    v = r.normal(size=D)
    return v / np.linalg.norm(v)


# Two components of task performance:
#   - a task-specific part, only learnable from that cluster's examples
#   - a shared "follow the instruction" part, learnable from ANY cluster
task_dirs = {c: cluster_vector(c) for c in CLUSTERS}
follow_dir = np.ones(D) / np.sqrt(D)


def train(seen_clusters):
    """Returns learned task-specific strength per cluster, and follow strength."""
    task_strength = {c: (1.0 if c in seen_clusters else 0.0) for c in CLUSTERS}
    # Instruction-following accrues with the NUMBER OF DISTINCT clusters seen,
    # with diminishing returns — this is wei2022flan's secondary finding.
    follow = 1 - np.exp(-len(seen_clusters) / 3.0)
    return task_strength, follow


def performance(task_strength, follow, cluster):
    base = 0.25                                   # chance level
    return base + 0.45 * task_strength[cluster] + 0.30 * follow


print("Held-out cluster evaluation (eq:held-out-cluster)\n")
print(f"{'clusters trained on':>20} {'held-out perf':>15} {'seen-task perf':>16}")
held_out = "reasoning"
pool = [c for c in CLUSTERS if c != held_out]
for k in range(0, len(pool) + 1):
    seen = pool[:k]
    ts, fol = train(seen)
    held = performance(ts, fol, held_out)
    seen_perf = (np.mean([performance(ts, fol, c) for c in seen])
                 if seen else float("nan"))
    print(f"{k:>20} {held:>15.3f} {seen_perf:>16.3f}")

ts0, f0 = train([])
ts_all, f_all = train(pool)
print(f"\nheld-out '{held_out}' with no instruction tuning : "
      f"{performance(ts0, f0, held_out):.3f}")
print(f"held-out '{held_out}' after 7 other clusters      : "
      f"{performance(ts_all, f_all, held_out):.3f}")
print(f"improvement on a task type never seen             : "
      f"{performance(ts_all, f_all, held_out) - performance(ts0, f0, held_out):+.3f}")

assert performance(ts_all, f_all, held_out) > performance(ts0, f0, held_out)

print("""
The held-out column rises even though not one example of that task type was in
the training data. Nothing task-specific was learned for it — the model's
task_strength for 'reasoning' is zero throughout. What improved is the shared
instruction-following component, which accrues from cluster DIVERSITY and
saturates.

That is wei2022flan's result in miniature, and it is the reason instruction
tuning is a general capability unlock rather than a way of teaching specific
tasks: the thing being learned is 'a request should be answered', and that
transfers to requests you never trained on.""")
```

## 9. Practical Example

A team has a base model and 3,000 hand-written examples of their customer
support process. They must decide how to spend the next month. Option one:
collect 30,000 more examples. Option two: add template variety and clean up the
3,000 they have.

The evidence says option two. The reason is worth understanding, not just taking
on trust.

```python {tier=A name=quality-versus-quantity}
"""Instruction data: does quality or quantity move the needle?"""
import numpy as np

rng = np.random.default_rng(3)


def simulate(n_examples, n_templates, quality, noise_floor=0.02):
    """A stand-in for downstream instruction-following quality.

    Three inputs, deliberately not symmetric:
      - n_examples: strong diminishing returns (log-shaped)
      - n_templates: teaches the INVARIANCE of eq:template-invariance
      - quality: bounds what can be learned at all — a ceiling, not a term
    """
    from_count = 0.30 * (1 - np.exp(-n_examples / 2000))
    from_templates = 0.25 * (1 - np.exp(-n_templates / 6))
    ceiling = quality
    raw = 0.25 + from_count + from_templates
    return min(raw, ceiling) - rng.normal(0, noise_floor)


print(f"{'option':<38} {'examples':>9} {'templates':>10} {'quality':>8} "
      f"{'result':>8}")
options = [
    ("as-is", 3_000, 2, 0.72),
    ("10x more examples, same templates", 30_000, 2, 0.72),
    ("same examples, 12 templates", 3_000, 12, 0.72),
    ("same examples, clean to high quality", 3_000, 2, 0.88),
    ("clean + diversify (one month)", 3_000, 12, 0.88),
    ("10x examples AND clean + diversify", 30_000, 12, 0.88),
]
results = {}
for name, n, k, q in options:
    r = simulate(n, k, q)
    results[name] = r
    print(f"{name:<38} {n:>9,} {k:>10} {q:>8.2f} {r:>8.3f}")

base = results["as-is"]
print(f"\n{'intervention':<38} {'gain over as-is':>17}")
for name, r in results.items():
    if name != "as-is":
        print(f"{name:<38} {r - base:>+17.3f}")

print("""
Three readings, and the third is the one that decides the month.

Diversifying templates on the data already collected beats collecting ten times
as much data with the same two templates. Example count has diminishing returns
because the model is re-weighting a mixture (eq:continuation-mixture), and
re-weighting does not need many samples; template diversity teaches an
INVARIANCE (eq:template-invariance), which is a different kind of thing.

But cleaning ALONE barely moves anything — less than the extra data does. That
is not a contradiction, it is what a ceiling means. At two templates the
configuration is nowhere near 0.72, so raising the cap to 0.88 has nothing to
bind on. Quality is not a term you add, it is a limit you eventually hit.

Hence the ordering. Diversify first, because it raises the achieved score; then
clean, because cleaning is what lets the raised score keep going. Doing them in
the other order looks like quality work that did not pay, and teams conclude
from that experience that data quality does not matter.""")
```

> PRODUCTION TIP: Before you collect more instruction data, measure the ceiling
> you are already hitting. Train on 25%, 50%, and 100% of what you have and plot
> the results. If the curve has flattened, more of the same data will not help.
> And making that curve costs only three short training runs.

## 10. Production Considerations

**Version the template together with the model.** The template is part of the
model, not part of the serving code. Store it in the model's repository. Load it
from there both in training and in serving. And add a test in CI (the automatic
checks that run on every code change) that compares it against a fixed "golden"
string. That is the mechanical defence from `template-mismatch`.

**Hold out task types, not just examples.** A random split tells you whether the
model learned your training data. Holding out a whole cluster of tasks tells you
whether it learned to follow instructions. That is what you actually want to know
({{eq:held-out-cluster}}).

**Remove your test items from the instruction set.**
{{ch:fm-datasets}}'s contamination problem applies at this scale too. It is even
easier to cause by accident. Instruction data distilled from a stronger model
often contains benchmark questions, because someone asked the teacher about them.

**Mix in pretraining data to limit regression.** Mixing a small share of
pretraining batches in with the instruction batches clearly reduces the loss of
skill on continuation-style tasks, at almost no cost.

**Keep a general held-out set that the instruction data never touches.**
Instruction-following metrics cannot see a loss of general skill, by their very
design. This is {{ch:nlp-contextual}}'s warning about catastrophic forgetting, in
its cheapest form.

**What to watch:** the rate of following instructions on a fixed test set, the
*refusal rate* (how often the model declines), the average response length (which
creeps upwards alarmingly easily), and the general held-out score. Length creep is
the early warning that your data is biased towards wordy answers.

## 11. Common Mistakes

**Beginners:**

*Counting loss on the instruction.* {{eq:loss-masking}} exists for a reason, and
{{eq:unmasked-gradient-share}} measures it: typically half the gradient is wasted.

*Using one template.* The model learns the single mapping instead of the
invariance {{eq:template-invariance}}. It then breaks easily when users word
things differently.

*Expecting instruction tuning to add knowledge.*
{{eq:adaptation-information-ratio}} again. It re-weights the modes in
{{eq:continuation-mixture}}. It does not add new ones.

**Experienced practitioners:**

*A template mismatch between training and serving.* This is the single most
expensive mistake in this chapter, and it produces no error. Write conversations
out as text with one shared function, used in both places.

*Splitting the data randomly instead of by task type.* A random split cannot tell
you whether you taught the tasks themselves rather than how to follow
instructions.

*Ignoring length bias.* Instruction data with long responses teaches the model to
be wordy. Human raters, who tend to prefer longer answers, then score that
wordiness as quality. This bias then builds up further in the preference data of
{{ch:fm-rlhf}}.

*Getting the multi-turn mask wrong.* Masking only the first assistant turn is a
silent bug. It throws away most of the value of a multi-turn dataset. The
`instruction-masking` listing checks for exactly this.

*Distilling from a stronger model without checking licensing or contamination.*
Both are real limits, and both are usually discovered late.

## 12. Failure Modes

**Template mismatch.** The serving format differs from the training format.
*Symptom:* worse quality with no error, often after someone reorganised unrelated
code. *Detection:* a golden-string check in CI.

**Capability regression.** The model gets worse at things the instruction data
did not cover. *Symptom:* none in the instruction metrics, by their design.
*Detection:* the untouched general held-out set. *Fix:* mix in pretraining data.

**Verbosity drift.** Responses grow longer during training. *Symptom:* the average
response length rises, and raters prefer the model for reasons that have nothing
to do with being correct. *Detection:* track length as a main metric.

**Format overfitting.** The model does very well on the training template and
poorly on rewordings. *Detection:* test with templates never seen in training.

**Collapse onto one response shape.** Every answer becomes a bulleted list, or
every answer starts with the same phrase. *Cause:* one pattern dominates the
instruction data. *Detection:* n-gram statistics (counts of short word runs) over
how generated answers begin.

**Over-refusal.** Examples meant to teach safety also teach the model to refuse
harmless requests that look similar on the surface. *This becomes a central
problem in {{ch:fm-rlhf}}*, where refusal is actively optimised for, not just
shown by example.

## 13. Alternatives

{#tbl:behaviour-shaping caption="Ways to make a base model behave usefully, by cost and by what they change. The first two change nothing about the model and are the correct first attempt; the last changes the most and is the subject of the next two chapters."}

| Method | Changes | Cost | Ceiling |
|---|---|---|---|
| Few-shot prompting | nothing | inference only | limited by context and consistency |
| System prompt | nothing | inference only | fragile to user input |
| Instruction tuning | weights, slightly | GPU-hours | format and behaviour, not preference |
| Preference optimisation | weights | GPU-hours + preference data | which of several good answers |
| Full RLHF | weights | GPU-days + pipeline | same, with online sampling |

**Which ones do the same job.** The first two give the model the task at the
moment of use, and a new prompt undoes them. Instruction tuning makes the
behaviour part of the weights. The last two do something instruction tuning
cannot. They optimise *which* of several acceptable answers is preferred.
Examples cannot express that, because an example shows one answer, not a ranking.
That gap is why {{ch:fm-rlhf}} exists.

**Few-shot prompting is the baseline to beat.** For narrow tasks it often does
about as well. It costs extra context on every request, which at scale is a real
price ({{ch:tf-complexity}}). But it needs no training, and no model file to keep
track of.

## 14. Evaluation

**Is the implementation correct?**

1. **Mask boundaries.** The first response token is trained on, the instruction
   tokens are not, and every assistant turn is covered. The `instruction-masking`
   assertions are this test.
2. **Template round-trip.** The golden-string check, in CI, in both training and
   serving.
3. **Size of the loss.** It should start below pretraining's final loss, because
   the model already models this kind of text well. A loss starting at $\log|V|$
   (the loss of pure guessing over the whole vocabulary) means the saved model
   did not load.

**Is the model any good?**

1. **Performance on held-out task types** {{eq:held-out-cluster}}. This is the
   measurement that tells following apart from memorising.
2. **Template robustness.** The same test, using wordings the model never saw.
3. **General skill on an untouched set.** This catches regression.
4. **Length and refusal statistics.** These catch drift.

**On human evaluation.** In the end, people judge how well a model follows
instructions. And people prefer longer, more confident answers, whether or not
they are correct. So any human evaluation of this stage must control for length.
Otherwise it measures wordiness. {{part:25}} treats this properly, and the problem
starts here.

## 15. Advanced Concepts

**Self-instruct and synthetic instruction data.** {{maturity:ESTABLISHED}}
Generate instructions and responses with a model, filter them, and train on the
result. It is cheap and effective. The risk is drift: each round narrows towards
the style of the model that generated it.

**Instruction backtranslation.** {{maturity:EMERGING}} Take documents that have
no labels, and generate believable instructions that would have produced them.
This gives instruction data from a text collection rather than from human
writers.

**Task-mixture optimisation.** {{maturity:EMERGING}} Choose how much weight each
task cluster gets so as to do best on held-out tasks, rather than sampling them
equally. We know variety matters. We do not know the best weighting.

**Long-context instruction tuning.** {{maturity:EMERGING}} Instruction data is
short. So a model tuned on it may follow instructions poorly when the input is
long. This mismatch between tuning and real use is easy to overlook.

**System-prompt training.** {{maturity:ESTABLISHED}} Train with many different
system prompts, so the model learns to take them into account rather than
treating them as ordinary text. This is what makes a system prompt reliable enough
to build on.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:fm-pretraining}} supplies the base model and the goal.
{{eq:instruction-tuning-loss}} is {{eq:clm-loss}} with a mask.
{{ch:fm-what-they-are}}'s {{eq:adaptation-information-ratio}} limits what this
stage can do. {{eq:continuation-mixture}} explains why such a limited change still
works so well. {{ch:nlp-contextual}} supplied fine-tuning and catastrophic
forgetting, and {{cite:howard2018}}'s recipe is this one at a smaller scale.
{{ch:dl-regularization}}'s argument about augmentation is
{{eq:template-invariance}}. {{ch:mle-pipelines}}'s train/serve skew is the
template mismatch.

**Looking ahead.** {{ch:fm-rlhf}} adds what examples cannot express: a preference
between acceptable answers. {{ch:fm-dpo}} makes that simpler.
{{ch:fm-distillation}} is where most instruction data actually comes from.
{{ch:llm-prompting}} is the alternative at the moment of use that this stage
competes with. {{part:14}} makes this stage cheaper in parameters, and
{{part:26}} is about prompts that reach past it to the base model underneath.

## 17. Exercises

**Beginner**

1. Give three believable base-model continuations of "Explain photosynthesis."
   Say why each one is reasonable.
2. Why is the loss masked to the response? What do you lose by not masking?
3. What is a chat template, and why must it match when serving?

**Intermediate**

4. Using {{eq:unmasked-gradient-share}}, compute the wasted share of the gradient
   for instructions of 200 tokens and responses of 50.
5. Explain {{eq:held-out-cluster}}. Explain why a held-out *task type* is a
   stronger test than held-out examples.
6. Compute the compute needed to instruction-tune on 20,000 examples averaging 300
   tokens on a 13B model. Express it as a fraction of a 2T-token pretraining run.

**Advanced**

7. Derive what {{eq:continuation-mixture}} implies: why can a small dataset
   re-weight modes but not create them? Relate this to
   {{eq:adaptation-information-ratio}}.
8. Design an experiment that separates "learned the task" from "learned to follow
   instructions". Say what result would tell them apart.
9. Argue whether instruction tuning should mix in pretraining data. Use the risk of
   regression and the cost in compute.

**Implementation**

10. Extend `instruction-masking` to handle a conversation where the assistant turn
    contains a tool call that should not be trained on. Assert that the mask is
    correct.
11. Implement the test from {{sec:10-production-considerations}}: train on
    25%, 50% and 100% of a dataset, and plot the curve to find the ceiling.
12. Implement template variety: train with 1, 3 and 10 templates, and test on a
    template never seen. Show the invariance appearing.
13. Build the golden-string CI check as a real test. Show it failing when a single
    whitespace character changes.

**Reasoning**

14. A team reports that instruction tuning made their model worse at completing
    code. Explain what probably happened and how to confirm it.
15. Explain why examples cannot express a preference between two good answers.
    Say what that means for the next chapter.

## 18. Interview Questions

**Beginner**

1. Why does a base model not answer questions?
2. What is instruction tuning, and what does it change?
3. What is loss masking?

**Intermediate**

4. What did FLAN show, and why is testing on held-out task types the right test?
5. Why does template variety matter?
6. How much compute does instruction tuning take compared with pretraining?

**Senior**

7. You have 3,000 examples and a month. More data or better data? Justify your
   answer.
8. Your model got worse after the serving code was reorganised. Walk through how
   you would find the cause.
9. When would you use few-shot prompting instead of instruction tuning?

**Systems**

10. Design the instruction-tuning pipeline: data versioning, template handling,
    evaluation, and the CI checks that prevent the failures in this chapter.
11. How do you detect a loss of skill caused by a stage whose own metrics cannot
    see it?

## 19. Research Questions

**What is the best mix of tasks?** Variety helps, with diminishing returns
{{cite:wei2022flan}}. But the weighting is chosen by habit. Optimise the cluster
weights directly for held-out performance, and report how much you gain over
equal sampling.

**How much of instruction tuning is just format?** Train on instruction data where
every response is replaced by a generic reply such as "Sure, here you go". That
teaches only that a request is followed by a response. Then measure how much of
the improvement remains. If much of it does, the field is spending too much effort
on response quality at this stage.

**Where does synthetic instruction data stop helping?** Self-instruct narrows
towards the generating model. Measure variety and quality on real tasks across
several rounds of self-generated data. Find the point where the narrowing starts
to win.

**Does following instructions in long inputs need long instruction data?**
Instruction sets are short, and real use often is not. Measure how well models
tuned on short data follow instructions as the input gets longer. The mismatch is
plausible, easy to test, and mostly unmeasured.

## 20. Chapter Summary

A base model does not answer questions because it was trained to continue text.
And in web text, a question is often followed by another question. Instruction
tuning fixes this with the *same goal* as pretraining
{{eq:instruction-tuning-loss}}. It applies that goal to instruction–response
pairs, with the loss counted only on the response {{eq:loss-masking}}.

**The stage is tiny and its effect is huge.** A 50,000-example dataset costs about
six parts per million of pretraining compute, roughly nineteen minutes on one
accelerator. Yet it produces most of the difference between a base model and
something a person would call usable. {{eq:continuation-mixture}} explains why.
Answering already exists as one mode among many, and re-weighting a mixture needs
vastly less information than learning its parts. It also predicts the limit: no
re-weighting creates a mode that is not there. That is
{{eq:adaptation-information-ratio}} from another direction.

**{{cite:wei2022flan}}'s result is about carrying over to new task types, not to
new tasks.** Training on many clusters and testing on a left-out cluster
{{eq:held-out-cluster}} shows improvement on a task type never seen. So what the
model learns is "a request should be answered", not any one task. Variety of
clusters matters more than the number of examples, with diminishing returns.

**Two implementation details carry most of the practical risk.** Loss masking
decides whether half the gradient is spent modelling instructions instead of
responses {{eq:unmasked-gradient-share}}. The multi-turn version of the bug
silently throws away most of a dataset's value. And the chat template is a
*contract*. A one-character difference between how text is written in training and
in serving gives a model that is quietly worse, with no error anywhere. That is
why the defence must be one shared function and a golden-string check, not just
being careful.

Finally, there is something this stage cannot reach. An example shows *one* good
answer. It cannot say that one acceptable answer is better than another. That is a
*preference*. It needs comparisons rather than examples, and it is what
{{ch:fm-rlhf}} is for.

## 21. Further Reading

{{cite:wei2022flan}} is the paper to read, and §2 is the experimental design. The
idea of holding out whole clusters is the contribution, more than any number in
the results. Read it asking how you would have designed the experiment. Notice
that the obvious design, holding out individual examples, would not have shown
anything interesting.

{{cite:ouyang2022}}'s §3.1 covers how human examples were collected. It is the
best published description of what human instruction data really looks like and
what it costs. The rest of that paper belongs to {{ch:fm-rlhf}}.

{{cite:touvron2023llama}} and the papers that followed it describe
instruction-tuning recipes in unusual detail, for models you can actually
download. That makes them better reading than a paper you cannot reproduce.

{{cite:gunasekar2023}}, from {{ch:fm-datasets}}, is worth reading again here. It
argues that carefully chosen data beats sheer volume. That is the same claim
`quality-versus-quantity` makes at the scale of instruction data. Together, the
two are the strongest case in this part of the book for spending effort on better
data rather than more data.

**Where to go next:** {{ch:fm-rlhf}} takes up what examples cannot teach: which of
several acceptable answers a person actually prefers. It also covers the machinery
that turns those comparisons into a training signal.
