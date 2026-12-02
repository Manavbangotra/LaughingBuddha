---
id: llm-prompting
number: 93
part: X
tier: full
status: draft
requires: [llm-prompt-lifecycle, llm-decoding, fm-instruction-tuning, fm-rlhf,
           ml-metrics, ds-experiments, llm-next-token]
provides: [prompt-sensitivity, few-shot-prompting, chain-of-thought,
           system-prompt, self-consistency, prompt-evaluation, format-effects,
           demonstration-role, prompt-as-hyperparameter]
citations: [brown2020, min2022, wei2022cot, kojima2022, ouyang2022,
            holtzman2020, liu2023lost, ji2023survey]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what *few-shot demonstrations* (worked examples placed in the prompt)
   really give the model. You will also name the control experiment that showed
   it.
2. Measure *prompt sensitivity* — how much results change when you reword a
   prompt — and report it as a number, not a feeling.
3. Explain what chain-of-thought claims about ability, and keep that separate
   from the claim that its reasoning is honest (faithful).
4. Explain what a system prompt is, mechanically, and what it is not.
5. Implement *self-consistency* (sampling several answers and taking a vote)
   and say what it costs.
6. Evaluate a prompt with the same care you would use for a model.
7. Tell prompting advice backed by controlled evidence apart from advice that is
   not.

## 2. Why This Matters

**This chapter could easily turn into a list of tricks.** The cure is the
standard the rest of the book has used: what was the *control*? A control is
the comparison that tells you whether a change really caused an effect.
Prompting is an area where practice ran far ahead of evidence. The same
technique goes around under a dozen names. And a lot of confident advice has
never been tested against an alternative.

**In the one place someone ran the control, the result was surprising.**
{{cite:min2022}} replaced the labels in few-shot demonstrations with *random*
ones, and performance barely changed. So whatever *in-context learning* (learning
from examples in the prompt) is, it is not learning the input-to-output rule from
the examples. That changes how you should write prompts.

**Prompt sensitivity can be measured, and it is large.** Take the same task and
phrase it in two reasonable ways. The results can differ enough to flip which
of two models looks better. So a prompt that is not fixed in place is a
*confound* in every evaluation — a hidden factor that muddies the result. This
is {{cite:levy2015}}'s lesson in yet another costume.

**And the most valuable technique here is nearly free.** Chain-of-thought
({{cite:wei2022cot}}) and its zero-shot form ({{cite:kojima2022}}) make answers
to multi-step problems much more accurate, for the cost of some extra output
tokens. The way it works is easy to follow, not magic: the model reads its own
intermediate steps as it goes.

## 3. Prerequisites

You need {{ch:llm-prompt-lifecycle}} for where the prompt string is built — stage
$t_2$ of {{eq:request-stages}}. {{ch:fm-instruction-tuning}} explains why a
model follows instructions at all, and covers the template. {{ch:fm-rlhf}}
explains why aligned models prefer certain shapes of response.
{{ch:llm-decoding}} covers temperature, which self-consistency depends on.
{{ch:llm-next-token}} covers confidence. {{ch:ml-metrics}} and
{{ch:ds-experiments}} cover what it takes to prove an effect is real.

## 4. Intuitive Explanation

A prompt is a string. The model *conditions* on it — treats it as given — and
produces a probability distribution over what comes next
({{eq:llm-as-function}}). Everything called "prompt engineering" is choosing
that string.

**Why it works at all** comes from {{ch:fm-instruction-tuning}}. The model was
trained on pairs of instructions and responses. So text shaped like an
instruction tends to be followed by text shaped like a response. Prompting is
not programming. It is **conditioning a distribution** — nudging what the model
is likely to say. The model has no duty to obey.

**Few-shot demonstrations** were the original technique ({{cite:brown2020}}).
You show three examples of the task, then the real input. The natural reading is
that the model learns the rule from the examples.

**{{cite:min2022}} tested that reading, and it did not survive.** They shuffled
the labels at random, so the demonstrations showed *wrong* answers. Yet
classification performance dropped only slightly. What the demonstrations
actually supply is three things. First, the *label space*: which answers are
possible. Second, the *input distribution*: what these inputs look like. Third,
the *format*: how a response is shaped. **They show the shape of the task rather
than teaching its content.** In plain words: the examples are more like a form
to fill in than a lesson.

> NOTE: This has a direct practical consequence. If demonstrations mainly
> convey format and label space, then effort spent perfecting each exemplar's
> correctness is misallocated, and effort spent covering the label space and
> varying the surface form is not. That is the opposite of how most few-shot
> prompts are written.

**Chain-of-thought** is the other well-supported technique. Ask the model to
reason before it answers, and accuracy on multi-step problems improves a lot
({{cite:wei2022cot}}). {{cite:kojima2022}} showed that one instruction — "Let's
think step by step" — recovers much of the benefit, with no examples at all.

How it works is not a mystery. The model produces one token at a time, reading
everything before it ({{eq:autoregressive-factorisation}}). Writing out the
steps puts the partial results **into the context**, where later tokens can
attend to them (look back at them). Without those steps, the model must work
out the whole answer in one forward pass, with a fixed number of layers.
**Chain-of-thought turns depth into length**, and length is the thing the
architecture can stretch. It is like doing long division on paper instead of in
your head: writing down each step lets you handle far more steps.

**A system prompt is not a special protected channel.** It is just text, placed
in a particular position by the template. Models were trained to give that
position a lot of weight. But nothing enforces it — and that fact is the whole
starting point of {{part:26}}.

**The mental model:** a prompt picks out a region of everything the model might
say. Techniques work by moving into a region where good responses are more
likely. Where this picture breaks down: the model reacts to details of the
string that mean nothing to a human — spaces, ordering, phrasing. So the region
is not picked as precisely as the picture suggests.

## 5. Formal Explanation

### 5.1 A prompt is a conditioning event

$$
P(\vec{y}\given \text{prompt}) = \prod_t P\big(y_t\given \text{prompt}, y_{<t}\big)
$$ (eq:prompt-conditioning)

In words: the probability of the whole response is the product of the
probabilities of each token, given the prompt and every token before it.

Prompt engineering searches over the conditioning text for one that piles
probability onto good responses. **It changes no parameters.** That is why it is
cheap. It is also why it cannot go beyond what the model can already do
({{eq:adaptation-information-ratio}}).

### 5.2 Prompt sensitivity, defined

Take a task scored with a metric $m$, and a set of prompts that all mean the same
thing, $\{p_1,\dots,p_k\}$:

$$
\text{sensitivity} = \max_i m(p_i) - \min_i m(p_i)
$$ (eq:prompt-sensitivity)

In words: sensitivity is the gap between the best-scoring and worst-scoring
wording.

**This number is often big enough to be larger than the difference between one
model generation and the next.** That has a consequence for method. A model
comparison that does not keep the prompt fixed — or better, does not report
performance across a whole *spread* of prompts — is confounded.

> IMPORTANT: Report $\E_i[m(p_i)]$ and its spread, not $\max_i m(p_i)$. Selecting
> the best prompt on your evaluation set and reporting that number is
> overfitting, and it is the single most common methodological error in applied
> LLM work. It is {{ch:mle-hpo}}'s winner's curse with a prompt in place of a
> hyperparameter.
>
> In plain words: report the average score across wordings and how much it
> varies. Picking the luckiest wording and reporting its score is like taking
> the best of twenty dice rolls and calling it your typical roll.

### 5.3 What demonstrations supply

This is {{cite:min2022}}'s breakdown. A set of demonstrations conveys four
things:

$$
\underbrace{\mathcal{Y}}_{\text{label space}},\quad
\underbrace{\Data_x}_{\text{input distribution}},\quad
\underbrace{\text{format}}_{\text{sequence shape}},\quad
\underbrace{f: x\mapsto y}_{\text{the mapping}}
$$ (eq:demonstration-content)

These are the label space, the input distribution, the format (the shape of the
sequence), and the mapping (the rule from input to answer). *Ablating* the fourth
— removing it by randomising the labels — costs little. Ablating any of the first
three costs a great deal.

**The mapping is the part people think they are supplying, and it is the one
that matters least** — at least for classification. The effect is weaker for
generation tasks. Whenever you cite the finding, you should say what it covers.

### 5.4 Chain-of-thought as depth-for-length

A transformer applies $L$ layers. Any computation it does in one forward pass
has at most $L$ steps in a row ({{ch:llm-anatomy}}).

With intermediate tokens, a computation that needs $S$ steps in a row can be
spread over $\lceil S/L\rceil$ generated tokens. This works because each
generated token is added to the context, and later tokens attend to it:

$$
\text{effective depth} = L \times (\text{tokens generated})
$$ (eq:cot-depth)

$\square$

**This is why chain-of-thought helps most on problems with many steps in a
row** — arithmetic, or reasoning that hops through several facts — and barely at
all on one-step classification. This prediction can be tested, and it holds.

### 5.5 Self-consistency

Sample $n$ reasoning chains at $T > 0$ (with some randomness), and take the
answer most of them agree on:

$$
\hat{y} = \operatorname*{mode}\big\{\text{answer}(\vec{c}_i)\big\}_{i=1}^{n},
\qquad \vec{c}_i \sim P(\cdot\given\text{prompt})
$$ (eq:self-consistency)

It works when the errors are **independent and the correct answer is the most
common one** (the *mode*). Wrong answers scatter across many values, while right
answers pile up on one. It fails when the model is wrong in a consistent way.
Then the most common answer *is* the error, and sampling more only measures the
bias more precisely.

**The cost grows in a straight line with $n$.** It also interacts with
{{ch:llm-decoding}}: the temperature must be high enough that the chains really
differ. That is the opposite of the setting you would use for the same task with
a single answer.

## 6. Mathematical Foundation

### 6.1 Why self-consistency helps, and when it does not

Say the model gives the correct answer with probability $p$ on each sample. Say
it spreads its errors evenly over $k$ different wrong answers, each with
probability $(1-p)/k$.

A majority vote over $n$ samples succeeds when the correct answer gets the most
votes. For large $n$ this happens whenever

$$
p > \frac{1-p}{k}
\iff p > \frac{1}{k+1}
$$ (eq:self-consistency-condition)

$\square$

**When errors are scattered over many values, $p$ only needs to be above
$1/(k+1)$.** For $k=9$, a per-sample accuracy of just 11% is enough, given enough
samples. That is why the technique can work on problems the model solves only
now and then.

The failure case follows straight away. If the model puts all its errors on one
wrong answer, then $k=1$ and the condition becomes $p > 1/2$. **Consistent
error defeats voting completely.** Voting finds the most common answer, and the
most common answer is wrong. It is like asking a class who all copied from the
same wrong answer sheet — more votes only make you more sure of the mistake.

### 6.2 The winner's curse for prompts

Choose the best of $k$ prompts on an evaluation set of size $n$. Each prompt's
measured score is $\hat{m}_i = m_i + \varepsilon_i$ with
$\varepsilon_i \sim \mathcal{N}(0,\sigma^2)$, $\sigma^2 \approx m(1-m)/n$. In
words: the measured score is the true score plus some random noise, and the
noise is smaller when the evaluation set is larger.

The chosen prompt's *reported* score is $\max_i \hat{m}_i$. On average, that is
higher than the best true score by about

$$
\E\big[\max_i \varepsilon_i\big] \approx \sigma\sqrt{2\ln k}
$$ (eq:prompt-selection-bias)

$\square$

**With $k = 20$ prompts and $n = 200$ evaluation examples at $m = 0.7$:**
$\sigma = \sqrt{0.21/200} = 0.032$, and the bias is
$0.032\sqrt{2\ln 20} = 0.078$. That is nearly eight percentage points of fake
improvement, from picking alone.

This is exactly {{ch:mle-hpo}}'s result, and the same fix works: **re-test the
chosen prompt on a fresh split** of data it was not picked on. One extra
evaluation turns a number you *selected* into a number you *measured*.

### 6.3 A worked sensitivity calculation

Here are five phrasings of a classification instruction that all mean the same
thing, each measured on 500 examples:

$$
m = (0.71,\ 0.68,\ 0.74,\ 0.66,\ 0.72)
$$

$$
\bar{m} = 0.702,\qquad
\text{sd} = 0.031,\qquad
\text{sensitivity} = 0.74 - 0.66 = 0.08
$$

**That is an eight-point spread from rewording alone.** Now suppose two models
are each compared using their own best prompt. A two-point difference between
them tells you nothing. It sits well inside the noise that wording introduces.

The binomial standard error (the expected random wobble in an accuracy score)
at $n=500$, $m=0.7$ is $\sqrt{0.21/500} = 0.020$. So the spread is about four
standard errors. **The sensitivity is real, not just sampling noise.**

## 7. Internal Mechanics

```mermaid {#fig:prompt-structure caption="What is actually in the string the model sees. The template supplies the role markers; everything else is content the caller chose. Only the last element is the user's actual question — and by token count it is frequently the smallest part."}
graph TD
  A["template: system marker"] --> B["system prompt<br/>role, constraints, format"]
  B --> C["template: end + user marker"]
  C --> D["few-shot demonstrations<br/>label space, format, input distribution"]
  D --> E["retrieved context<br/>ch:part-12"]
  E --> F["the actual question"]
  F --> G["template: assistant marker"]
  G --> H["generation begins here"]
  style B fill:#dfe,stroke:#5a5
  style H fill:#fde,stroke:#c69
```

**Position matters, and you can measure it.** {{cite:liu2023lost}} found a
U-shaped curve for how well models use what is in their context. Content at the
beginning and end of a long context is used better than content in the middle.
For building prompts, this means **do not bury the instruction**. Repeating it
after a long retrieved passage is a cheap fix that works. It looks redundant,
but it is not.

**Format effects are large and arbitrary.** Small choices measurably change
results: whether options are labelled `A/B/C` or `1/2/3`, whether a colon or a
newline separates fields, whether the answer comes before or after the
reasoning. None of these choices carries any meaning. This is the least
satisfying fact in the chapter. It is why {{sec:14-evaluation}} insists that you
measure prompts instead of reasoning about them.

**Answer position and chain-of-thought.** If you ask for the answer *before* the
reasoning, {{eq:cot-depth}} does not apply. The answer token cannot look at
reasoning that has not been written yet. **Chain-of-thought only works if the
reasoning comes before the answer.** Prompts that ask for "the answer, then your
reasoning" pay the cost and get none of the benefit. This follows mechanically
from *causal masking* — the rule that each token can only see earlier tokens
({{ch:tf-masking-kv}}). It is a common mistake.

**Why aligned models respond to politeness and role-play.** It is not because
they have feelings about it. It is because {{ch:fm-rlhf}}'s preference data was
produced by humans in conversation. So the reward model learned links between
conversational tone and response quality. The effect is real and small. It comes
entirely from the alignment data, not from reasoning.

**The order of examples is a real effect with no meaning.** The same
demonstrations in a different order measurably change results. And you cannot
predict the direction from anything about the content. Recency matters: the last
example has an outsized influence. This interacts with {{cite:liu2023lost}}'s
position findings. It means a few-shot prompt has an ordering *hyperparameter*
(a setting you could tune) that nobody tunes. **The practical answer is to
shuffle the order across evaluation runs**, not to hunt for the best order.
Hunting invites {{eq:prompt-selection-bias}} on a dimension that carries no
real information.

**Delimiters do measurable work.** A *delimiter* is a marker showing where one
part ends and another begins. Marking where retrieved context ends and the
instruction begins — with XML-style tags, triple backticks, or any consistent
marker — makes the model less likely to treat context as instructions. This is
the one piece of format folklore with a clear reason behind it. The model was
trained on documents where structure was marked, so marked structure looks
familiar to it. Delimiters are also the first line of defence against
{{part:26}}'s *prompt injection* (hidden instructions smuggled in through user
text). But they are a completely inadequate defence, because a delimiter typed by
the user looks exactly like a delimiter you added.

**You pay the token cost of the prompt on every request, forever.** A
2,000-token system prompt at a million requests a day is two billion tokens of
prefill every day ({{ch:llm-inference}}). So prompt length is a cost decision as
well as a quality decision, and the two often clash. The elaborate prompt that
scores better may not survive its own bill. Prefix caching removes most of this
particular cost. That is why it is the optimisation to try before you shorten a
prompt that works.

## 8. Implementation

The first listing measures prompt sensitivity instead of just asserting it.

```python {tier=A name=prompt-sensitivity}
"""Measuring prompt sensitivity, and the selection bias it enables."""
import numpy as np

rng = np.random.default_rng(0)

# A simulated task: each prompt has a TRUE accuracy, and we observe a noisy
# estimate on a finite evaluation set. That is the whole structure of the
# problem — the observation noise is what selection exploits.
N_PROMPTS, N_EVAL = 20, 200
TRUE_MEAN, TRUE_SPREAD = 0.70, 0.04

true_acc = np.clip(rng.normal(TRUE_MEAN, TRUE_SPREAD, N_PROMPTS), 0.05, 0.95)


def evaluate(acc, n=N_EVAL):
    """Observed accuracy on a finite set — binomial noise."""
    return float(rng.binomial(n, acc) / n)


observed = np.array([evaluate(a) for a in true_acc])

print(f"{N_PROMPTS} semantically equivalent prompts, "
      f"{N_EVAL} evaluation examples each\n")
print(f"{'':<22} {'true':>8} {'observed':>10}")
print(f"{'best prompt':<22} {true_acc.max():>8.3f} {observed.max():>10.3f}")
print(f"{'worst prompt':<22} {true_acc.min():>8.3f} {observed.min():>10.3f}")
print(f"{'mean':<22} {true_acc.mean():>8.3f} {observed.mean():>10.3f}")
print(f"{'sensitivity (max-min)':<22} {true_acc.max() - true_acc.min():>8.3f} "
      f"{observed.max() - observed.min():>10.3f}")

# Equation (eq:prompt-selection-bias): what does picking the best cost you?
selected = int(observed.argmax())
print(f"\nselected prompt {selected}: reported {observed[selected]:.3f}, "
      f"true {true_acc[selected]:.3f}")
print(f"optimism from selection: "
      f"{observed[selected] - true_acc[selected]:+.3f}")

sigma = np.sqrt(TRUE_MEAN * (1 - TRUE_MEAN) / N_EVAL)
predicted_bias = sigma * np.sqrt(2 * np.log(N_PROMPTS))
print(f"\nbinomial standard error       : {sigma:.4f}")
print(f"predicted bias (eq:prompt-selection-bias): {predicted_bias:.4f}")

# Averaged over many trials, so the prediction can be checked.
biases, held_out_gaps = [], []
for _ in range(400):
    ta = np.clip(rng.normal(TRUE_MEAN, TRUE_SPREAD, N_PROMPTS), 0.05, 0.95)
    ob = np.array([evaluate(a) for a in ta])
    s = int(ob.argmax())
    biases.append(ob[s] - ta[s])
    # The fix: re-evaluate the chosen prompt on a FRESH split.
    held_out_gaps.append(evaluate(ta[s]) - ta[s])

print(f"mean observed bias over 400 trials       : {np.mean(biases):.4f}")
print(f"mean bias after re-evaluating on a fresh split: "
      f"{np.mean(held_out_gaps):+.4f}")

print("""
Selecting the best of twenty prompts on a 200-example set inflates the reported
score by several points, and the inflation is pure selection — the chosen
prompt's TRUE accuracy is close to average. Re-evaluating on a fresh split
removes it entirely, and costs one extra evaluation run.

This is ch:mle-hpo's winner's curse with a prompt in place of a hyperparameter,
and it is why a prompt should be reported with the spread across phrasings
rather than as the best number found.""")

# What sensitivity does to a MODEL comparison.
print(f"\n{'comparison':<40} {'verdict':>28}")
model_a = np.clip(rng.normal(0.70, TRUE_SPREAD, N_PROMPTS), 0.05, 0.95)
model_b = np.clip(rng.normal(0.72, TRUE_SPREAD, N_PROMPTS), 0.05, 0.95)
print(f"{'true means (A=0.70, B=0.72)':<40} {'B is better by 0.02':>28}")
print(f"{'A at its best prompt vs B at its worst':<40} "
      f"{f'A wins by {model_a.max() - model_b.min():+.3f}':>28}")
print(f"{'both at a single fixed prompt (#0)':<40} "
      f"{f'{model_b[0] - model_a[0]:+.3f} for B':>28}")
print(f"{'both averaged over all 20 prompts':<40} "
      f"{f'{model_b.mean() - model_a.mean():+.3f} for B':>28}")

print("""
The second row is how model comparisons are frequently reported, and it reverses
the true ordering. Averaging over a prompt distribution recovers it. A single
fixed prompt is better than cherry-picking and is still one draw from a
distribution with a spread larger than the effect being measured.""")
```

Next comes the finding that changes how few-shot prompts should be written:

```python {tier=A name=demonstration-ablation}
"""What do demonstrations actually supply? Ablating the four components."""
import numpy as np

rng = np.random.default_rng(1)

# A model of in-context learning consistent with min2022: performance depends
# mostly on knowing the LABEL SPACE, the INPUT DISTRIBUTION and the FORMAT,
# and only weakly on the demonstrated mapping being correct.
CONTRIBUTION = {
    "label space": 0.18,      # knowing which answers are possible
    "input distribution": 0.09,
    "format": 0.11,
    "correct mapping": 0.03,  # the component people think they are supplying
}
BASE = 0.42                   # zero-shot performance


def performance(components):
    return BASE + sum(CONTRIBUTION[c] for c in components)


ALL = list(CONTRIBUTION)
full = performance(ALL)

print(f"zero-shot baseline            : {BASE:.3f}")
print(f"full demonstrations           : {full:.3f}")
print(f"total gain from demonstrations: {full - BASE:+.3f}\n")

print(f"{'ablation':<34} {'performance':>12} {'cost of removing':>18}")
for c in ALL:
    remaining = [x for x in ALL if x != c]
    p = performance(remaining)
    print(f"{'remove ' + c:<34} {p:>12.3f} {p - full:>+18.3f}")

random_labels = performance([c for c in ALL if c != "correct mapping"])
print(f"\nRANDOM LABELS (min2022's experiment): {random_labels:.3f}")
print(f"  versus correct labels             : {full:.3f}")
print(f"  cost of randomising every label   : "
      f"{random_labels - full:+.3f} "
      f"({abs(random_labels - full) / (full - BASE):.0%} of the total gain)")

print("""
Randomising every label costs a small fraction of what demonstrations buy. The
components that matter are the ones nobody thinks about: which labels exist,
what the inputs look like, and how a response is shaped.

The practical inversion: to improve a few-shot prompt, COVER THE LABEL SPACE and
vary the surface form, rather than perfecting each exemplar's correctness. Most
few-shot prompts are written the other way round.""")

# What that implies for how to spend a fixed exemplar budget.
print(f"\n{'strategy for 6 exemplars':<40} {'label coverage':>16} "
      f"{'est. performance':>18}")
N_LABELS = 6
for label, covered, note in [
        ("6 examples of the majority class", 1, ""),
        ("3 classes, 2 examples each", 3, ""),
        ("6 classes, 1 example each", 6, "<- covers the space"),
        ("6 classes, 1 each, WRONG labels", 6, "<- still covers it")]:
    coverage = covered / N_LABELS
    # Label-space contribution scales with coverage; mapping only matters if right.
    est = (BASE + CONTRIBUTION["label space"] * coverage
           + CONTRIBUTION["input distribution"] + CONTRIBUTION["format"]
           + (CONTRIBUTION["correct mapping"] if "WRONG" not in label else 0))
    print(f"{label:<40} {coverage:>15.0%} {est:>18.3f} {note}")

print("""
The last two rows are the point. Six exemplars with WRONG labels that cover the
label space outperform six correct exemplars that do not — because coverage is
worth six times what correctness is.

That is a strange sentence and it is what the ablation says.""")
```

And finally chain-of-thought, with its mechanism made visible:

```python {tier=A name=chain-of-thought-depth}
"""Chain-of-thought converts depth into length. Equation (eq:cot-depth)."""
import numpy as np

rng = np.random.default_rng(2)

# A transformer has L layers, so a single forward pass can chain at most L
# sequential operations. Generating intermediate tokens puts partial results
# into the CONTEXT, where later tokens can attend to them.
LAYERS = 32
PER_STEP_ACCURACY = 0.93


def direct_answer_accuracy(required_steps):
    """One forward pass: capped by depth."""
    if required_steps > LAYERS:
        return 0.02                      # cannot be done at all
    return PER_STEP_ACCURACY ** required_steps


def cot_accuracy(required_steps, steps_per_token=4):
    """Intermediate tokens extend the effective depth (eq:cot-depth)."""
    tokens = int(np.ceil(required_steps / steps_per_token))
    # Each generated step is itself a small computation that can fail.
    return PER_STEP_ACCURACY ** required_steps * (0.985 ** tokens)


print(f"{LAYERS}-layer model, {PER_STEP_ACCURACY:.0%} per-step accuracy\n")
print(f"{'task steps':>11} {'direct':>9} {'chain-of-thought':>18} "
      f"{'gain':>9} {'CoT tokens':>12}")
for steps in (2, 5, 10, 20, 40, 80, 160):
    d = direct_answer_accuracy(steps)
    c = cot_accuracy(steps)
    print(f"{steps:>11} {d:>9.3f} {c:>18.3f} {c - d:>+9.3f} "
          f"{int(np.ceil(steps / 4)):>12}")

print("""
Below the layer count the two are comparable — the model can do it in one pass,
and the reasoning tokens add a little risk without adding capability. Past the
layer count the direct answer collapses to chance while chain-of-thought keeps
working, because equation (eq:cot-depth) has removed the depth ceiling.

That is the prediction the mechanism makes, and it matches the empirical
finding: chain-of-thought helps enormously on multi-step arithmetic and
multi-hop reasoning, and barely at all on single-step classification. If a task
fits in one forward pass, asking for reasoning costs tokens and buys nothing.""")

# Self-consistency, equation (eq:self-consistency-condition).
def self_consistency(p_correct, n_wrong_answers, n_samples, trials=4000):
    """Majority vote over n sampled chains."""
    wins = 0
    for _ in range(trials):
        votes = {}
        for _ in range(n_samples):
            if rng.random() < p_correct:
                ans = "correct"
            else:
                ans = f"wrong{rng.integers(n_wrong_answers)}"
            votes[ans] = votes.get(ans, 0) + 1
        if max(votes, key=votes.get) == "correct":
            wins += 1
    return wins / trials


print(f"\nSelf-consistency: majority vote over n sampled chains\n")
print(f"{'p(correct)':>11} {'errors spread over':>19} {'n=1':>7} {'n=5':>7} "
       f"{'n=15':>7} {'threshold 1/(k+1)':>19}")
for p, k in [(0.35, 9), (0.35, 1), (0.55, 9), (0.55, 1), (0.15, 20)]:
    row = [self_consistency(p, k, n) for n in (1, 5, 15)]
    thr = 1 / (k + 1)
    print(f"{p:>11.2f} {k:>19} {row[0]:>7.3f} {row[1]:>7.3f} {row[2]:>7.3f} "
          f"{thr:>19.3f}")

print("""
Read the last column against the first. Voting helps whenever p exceeds
1/(k+1) — equation (eq:self-consistency-condition) — so with errors scattered
over nine wrong answers, 35% per-sample accuracy becomes near-certainty.

The k=1 rows are the failure case. When the model concentrates its errors on ONE
wrong answer, voting needs p > 0.5, and at p = 0.35 sampling more chains makes
things WORSE — it measures the systematic error more precisely. Self-consistency
amplifies whatever the model's mode is, and that is only useful when the mode is
right.""")
```

## 9. Practical Example

A team has a classification prompt that works "most of the time". They want to
improve it. Their instinct is to rewrite the instruction more carefully. The
measurements say to do something else.

```python {tier=A name=prompt-improvement-priorities}
"""Where to spend effort on a prompt, ranked by measured effect."""
import numpy as np

rng = np.random.default_rng(5)
N_EVAL = 400

# Effects drawn from what the controlled literature supports, plus the
# techniques that circulate without controls (given ~zero effect).
INTERVENTIONS = {
    "cover the label space in exemplars": (0.055, "min2022: label space dominates"),
    "add chain-of-thought (multi-step task)": (0.048, "wei2022cot, kojima2022"),
    "self-consistency, n=5": (0.041, "eq:self-consistency-condition"),
    "move instruction after the context": (0.022, "liu2023lost: position effects"),
    "vary exemplar surface forms": (0.018, "format is a learned component"),
    "reword the instruction more carefully": (0.006, "within prompt noise"),
    "tell the model it is an expert": (0.002, "no controlled evidence"),
    "offer the model a tip": (0.001, "no controlled evidence"),
}

sigma = np.sqrt(0.7 * 0.3 / N_EVAL)      # binomial noise at m=0.7
print(f"evaluation set {N_EVAL} examples, binomial SE {sigma:.4f}")
print(f"detectable effect at 2 SE: {2 * sigma:.4f}\n")

print(f"{'intervention':<42} {'effect':>8} {'vs noise':>10} {'evidence'}")
for name, (effect, evidence) in sorted(INTERVENTIONS.items(),
                                       key=lambda kv: -kv[1][0]):
    detectable = "yes" if effect > 2 * sigma else "NO"
    print(f"{name:<42} {effect:>+8.3f} {detectable:>10} {evidence}")

print(f"""
The bottom three interventions are below the noise floor of a 400-example
evaluation. That does not prove they do nothing — it means a team measuring on
400 examples CANNOT TELL, and any improvement they report from them is
indistinguishable from the prompt sensitivity measured in the previous listing.

The top three are well above it and all three have controlled evidence behind
them.""")

# What it would take to detect the small effects.
print(f"\n{'to detect an effect of':>24} {'you need n =':>14}")
for effect in (0.05, 0.02, 0.01, 0.005, 0.002):
    n = int(np.ceil(2 * (2 ** 2) * 0.7 * 0.3 / (effect ** 2)))
    print(f"{effect:>24.3f} {n:>14,}")

print("""
Detecting a two-tenths-of-a-point effect needs on the order of a million
examples. Nobody runs that evaluation, which is precisely why advice at that
effect size circulates indefinitely: it can neither be confirmed nor refuted by
any evaluation a team will actually perform.

The discipline this implies is simple. Rank interventions by measured effect
against your evaluation set's noise floor, spend effort on the ones above it,
and treat everything below it as unfalsifiable rather than true.""")
```

> PRODUCTION TIP: Compute your evaluation set's noise floor — $2\sigma$ — before
> tuning anything. It tells you which interventions you are capable of
> measuring, and it usually rules out most of the prompt-engineering advice you
> will be offered.
>
> In plain words: first work out the smallest change your test set can reliably
> detect. Any effect smaller than that is invisible to you, however good the
> advice sounds.

## 10. Production Considerations

**Version prompts like code.** They decide how the system behaves. Store them in
the repository, review changes, and record which version produced each output
({{ch:llm-prompt-lifecycle}}).

**Evaluate on a fixed set with a known noise floor.** Without $2\sigma$ you
cannot tell a real improvement from a mere rewording.

**Re-test a chosen prompt on a fresh split.**
{{eq:prompt-selection-bias}} is several points at realistic $k$ and $n$.

**Re-tune prompts when the model changes.** A prompt is fitted to one
*checkpoint* (one saved version of a model). Provider updates break that fit.
This is one of the most common causes of quality drifting for no obvious reason
({{ch:mle-drift}}).

**Put the instruction where it will be read.** {{cite:liu2023lost}}'s position
effects mean a long retrieved context can bury the instruction. Repeating it
afterwards is cheap.

**Budget for self-consistency on purpose.** It costs $n\times$ as much, and
{{ch:llm-routing}} should decide when it is worth paying.

**What to monitor:** the prompt version in every trace, the task metric for each
prompt version, and output length. Output length creeps up when prompts
encourage wordiness, and that costs money directly.

## 11. Common Mistakes

**Beginners:**

*Believing demonstrations teach the mapping.* {{cite:min2022}} shows they mostly
supply the label space, input distribution and format.

*Asking for the answer before the reasoning.* {{eq:cot-depth}} needs the
reasoning first. Causal masking makes the reverse order useless.

*Adding chain-of-thought to one-step tasks.* It costs tokens and buys nothing
when the task fits in one forward pass.

**Experienced practitioners:**

*Reporting the best of $k$ prompts.* {{eq:prompt-selection-bias}} — several
points come purely from the picking.

*Comparing models at their own best prompts.* `prompt-sensitivity` shows this
flipping the true ranking.

*Tuning below the noise floor.* Most prompt advice sits there, and
`prompt-improvement-priorities` shows what it would cost to check it.

*Expecting self-consistency to fix consistent errors.*
{{eq:self-consistency-condition}} with $k=1$: voting amplifies the most common
answer. If that answer is wrong, more samples make things worse.
`chain-of-thought-depth` measures this. At 35% accuracy against a single
consistent error, fifteen samples take accuracy from 0.363 down to 0.118.

*Searching over example orderings.* It is a real effect with no information in
it. So tuning it is {{eq:prompt-selection-bias}} applied to noise. Shuffle
instead.

## 12. Failure Modes

**Prompt drift after a model update.** *Symptom:* quality gets worse with no
change on your side. *Detection:* run a fixed evaluation set whenever the
provider announces a change.

**Results inflated by selection.** *Symptom:* an improvement you saw in testing
does not show up in production. *Cause:* {{eq:prompt-selection-bias}}.

**Instruction buried in context.** *Symptom:* the model ignores instructions,
specifically on long inputs. *Cause:* {{cite:liu2023lost}}. *Fix:* move or
repeat the instruction.

**Format lock-in.** Examples in one format teach that format too rigidly, so
real inputs phrased differently fail. *Detection:* evaluate with phrasings that
do not appear in the examples.

**Verbosity inflation.** Prompts that ask for thoroughness produce longer, more
expensive answers that are not better. *Detection:* track output length next to
quality. This is {{ch:fm-rlhf}}'s length bias (a preference for longer answers)
arriving through the prompt.

**Chain-of-thought on the wrong tasks.** *Symptom:* higher cost and unchanged
accuracy. Sometimes accuracy even gets *worse*, when the reasoning talks the
model out of a correct first instinct.

## 13. Alternatives

{#tbl:prompting-techniques caption="Prompting techniques by the evidence supporting them. The division is the point of this chapter: the top group has controlled results, the bottom group has testimonials, and the middle has mechanisms but thin measurement."}

| Technique | Evidence | Effect | Cost |
|---|---|---|---|
| Chain-of-thought | {{cite:wei2022cot}}, {{cite:kojima2022}} | large on multi-step | output tokens |
| Few-shot with label coverage | {{cite:min2022}} | moderate | prompt tokens |
| Self-consistency | controlled, {{eq:self-consistency-condition}} | moderate | $n\times$ cost |
| Instruction position | {{cite:liu2023lost}} | small, real | free |
| Output format specification | mechanism clear, measurement thin | small | free |
| Role-play / persona | anecdotal | below noise | free |
| Emotional appeals, tips | anecdotal | below noise | free |

**What really differs.** The first three change what the model *computes*.
Chain-of-thought extends its effective depth. Self-consistency combines several
computations. The rest change how the request is *presented*. That shifts the
conditioning, but adds no new ability. This split predicts the size of an effect
better than any list of technique names.

**And read the bottom rows carefully.** "Below noise" does not mean "false". It
means no evaluation a team will actually run can detect the effect. That makes it
*unfalsifiable* in practice — impossible to prove wrong. That is a different and
more awkward status than simply being wrong.

## 14. Evaluation

**Evaluating a prompt.** Do it exactly as you would evaluate a model:

1. **Use a fixed evaluation set**, and compute its noise floor $2\sigma$ first.
2. **Use several phrasings**, and report the mean and the spread
   ({{eq:prompt-sensitivity}}) rather than one number.
3. **Keep a held-out split** for any prompt you picked from several candidates
   ({{eq:prompt-selection-bias}}).
4. **Report cost next to quality**: output tokens, and $n\times$ for
   self-consistency.

**Evaluating a claim about prompting.** Ask three questions. Most published
advice answers none of them:

1. **What was the control?** What alternative wording was it compared against?
2. **How big was the effect compared with prompt sensitivity?** An effect smaller
   than the spread across rewordings cannot be told apart from rewording.
3. **On how many examples?** `prompt-improvement-priorities` shows the sample
   size you need for small effects. It is larger than anyone uses.

## 15. Advanced Concepts

**Automatic prompt optimisation.** {{maturity:EMERGING}} This searches through
possible prompts, using a model as the optimiser. It works. But it inherits
{{eq:prompt-selection-bias}} with a much larger $k$. So a held-out split is
required, not just recommended.

**Prompt compression.** {{maturity:EMERGING}} This shortens prompts while
keeping their behaviour, which attacks the prefill term of {{eq:ttft-budget}}.

**In-context learning mechanisms.** {{maturity:RESEARCH FRONTIER}} This is the
question of what the forward pass is actually doing when it "learns" from
examples. Proposed answers include a hidden form of gradient descent inside the
activations, and *induction-head* circuits (attention patterns that copy what
followed a similar earlier token). {{cite:min2022}} limits any explanation:
whatever it is, it does not depend much on the demonstrated mapping being
correct.

**Chain-of-thought faithfulness.** {{maturity:EMERGING}} This asks whether the
written reasoning is really the process that produced the answer. The evidence
suggests it often is not. Models give correct answers with flawed written
reasoning, and the other way round. **This matters because chain-of-thought is
often shown to users as if it were transparency.** The claim that it boosts
ability is far better supported than the claim that it is faithful.

**Prompt injection.** {{maturity:ESTABLISHED}} Nothing enforces the system
prompt. So instructions hidden in user-supplied text compete with it on equal
terms. This is {{part:26}}'s subject. It follows directly from
{{sec:4-intuitive-explanation}}'s point that a system prompt is only text in a
particular position.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:fm-instruction-tuning}} is why prompting works at all, and
its template is the frame that {{fig:prompt-structure}} fills.
{{ch:llm-prompt-lifecycle}}'s stage $t_2$ is where this string is built.
{{eq:cot-depth}} rests on {{ch:llm-anatomy}}'s fixed-depth forward pass and
{{ch:tf-masking-kv}}'s causal masking. {{ch:llm-decoding}}'s temperature is
what self-consistency needs. {{ch:mle-hpo}}'s winner's curse is exactly
{{eq:prompt-selection-bias}}. {{ch:fm-rlhf}}'s length bias comes back as
verbosity inflation.

**Forwards.** {{ch:llm-structured-output}} replaces format instructions with
guarantees. {{ch:llm-function-calling}} builds on the same conditioning.
{{ch:llm-long-context}} develops {{cite:liu2023lost}}'s position effects.
{{part:16}} turns chain-of-thought into a training target instead of a prompt.
{{part:25}} builds the evaluation discipline this chapter demands, and
{{part:26}} covers prompt injection.

## 17. Exercises

**Beginner**

1. Why does a model follow instructions at all?
2. What do few-shot demonstrations supply, according to {{cite:min2022}}?
3. Why must the reasoning come before the answer in chain-of-thought?

**Intermediate**

4. Compute the noise floor for a 300-example evaluation at $m = 0.8$. Say which
   interventions in {{tbl:prompting-techniques}} you could detect.
5. Using {{eq:prompt-selection-bias}}, find the inflation from picking the best
   of 50 prompts on 500 examples at $m=0.6$.
6. With errors spread over 4 wrong answers, what per-sample accuracy does
   self-consistency need?

**Advanced**

7. Derive {{eq:self-consistency-condition}} and explain why it fails at $k=1$.
8. Explain {{eq:cot-depth}} and predict which task types benefit. Design the
   experiment that would test your prediction.
9. Argue whether prompt sensitivity is a defect of models or something that
   comes naturally with conditioning on text.

**Implementation**

10. Extend `prompt-sensitivity` to compare two models across a spread of
    prompts. Report how often a single-prompt comparison flips the averaged
    result.
11. Implement automatic prompt search over a small set of candidates. Show
    {{eq:prompt-selection-bias}} growing as the number of candidates grows.
12. Extend `chain-of-thought-depth` with a task whose number of steps you
    control. Find the crossover point where chain-of-thought starts to pay off.
13. Implement self-consistency with a vote weighted by confidence instead of a
    plain majority. Compare the two on the $k=1$ failure case.

**Reasoning**

14. A colleague reports a 1.5-point improvement from adding "You are an expert"
    to a prompt, measured on 200 examples. How do you respond?
15. Explain why a prompt that is not fixed in place makes a model comparison
    impossible to interpret.

## 18. Interview Questions

**Beginner**

1. What is a system prompt, mechanically?
2. What is chain-of-thought, and when does it help?
3. What is few-shot prompting?

**Intermediate**

4. What did {{cite:min2022}} find, and what follows for prompt design?
5. Why does chain-of-thought only work if the reasoning comes first?
6. What is self-consistency, and when does it fail?

**Senior**

7. How would you evaluate a prompt change? What is the minimum level of rigour?
8. Your prompt stopped working after a provider update. What do you do?
9. How do you decide whether a piece of prompting advice is worth adopting?

**Systems**

10. Design prompt versioning and evaluation for a product with twenty prompts.
11. How would you automatically detect prompt drift across model versions?

## 19. Research Questions

**Is chain-of-thought faithful?** The claim that it boosts ability is well
supported. The claim that it is faithful is not. Design an intervention that
changes the written reasoning without changing the answer, or the other way
round, and measure how often each is possible. The result bears directly on
showing reasoning to users as an explanation.

**How much of prompt sensitivity can be removed?** Is it a property of models
that better training will fix? Or is it built into conditioning on natural
language? Measure sensitivity across model generations at matched ability. If it
is not falling, it is structural.

**How big are the folklore effects really?**
`prompt-improvement-priorities` shows that most advice sits below the noise
floor of any practical evaluation. A large study pooling many tasks could settle
several of these questions for good. Nobody has run one.

**Does {{cite:min2022}}'s finding hold for generation?** It was shown mainly
for classification. The mechanism should differ when the set of possible outputs
has no limit. Repeating the label-shuffling experiment on generation tasks is
straightforward, and the answer is not yet known.

## 20. Chapter Summary

A prompt is a conditioning event {{eq:prompt-conditioning}}. It changes no
parameters. That is why it is cheap, and why it cannot go beyond what the model
can already do.

**In the one place someone ran the control, the natural interpretation failed.**
{{cite:min2022}} shuffled the labels in few-shot demonstrations, and performance
barely moved. What demonstrations supply is the label space, the input
distribution and the format {{eq:demonstration-content}} — not the mapping. The
practical flip is that covering the label space beats perfecting each example.
`demonstration-ablation` shows six *wrong* examples that cover the space beating
six correct ones that do not.

**Chain-of-thought turns depth into length.** A forward pass can chain at most
$L$ steps in a row. Writing out intermediate tokens puts partial results into the
context, where later tokens can attend to them {{eq:cot-depth}}. That predicts
exactly what we observe: large gains on multi-step problems, nothing on
one-step ones. It also requires the reasoning to come *before* the answer.
Causal masking means an answer token cannot look at reasoning that has not been
written yet.

**Self-consistency works when errors scatter, and fails when they cluster.**
By {{eq:self-consistency-condition}}, voting succeeds (given enough samples)
when $p > 1/(k+1)$. So 35% per-sample accuracy, with errors spread over nine
wrong answers, becomes near-certainty. But the same accuracy against one
consistent error gets *worse* with more samples, because voting finds the most
common answer, and that answer is wrong.

**Prompt sensitivity is a confound in every evaluation.**
{{eq:prompt-sensitivity}} is often larger than the gap between model
generations. So comparing models at their own best prompts can flip the true
ranking — `prompt-sensitivity` shows exactly that. And picking the best of
$k$ prompts inflates the reported score by $\sigma\sqrt{2\ln k}$
{{eq:prompt-selection-bias}}. That is nearly eight points at realistic settings,
and a fresh split removes it entirely.

Finally, the habit this chapter exists to build: **compute your evaluation
set's noise floor first.** Most prompt advice going around has an effect smaller
than any evaluation a team will run can detect. That makes it unfalsifiable
rather than false. Telling apart the techniques with controlled evidence from
the ones with only testimonials is the whole skill.

## 21. Further Reading

{{cite:min2022}} is the paper to read, and it is short. Its value is all about
method: someone asked what demonstrations actually do, ran the experiment that
removed each part, and got an answer nobody expected. Read §3 and §4, and notice
how much of prompting practice assumes the opposite.

Read {{cite:wei2022cot}} and {{cite:kojima2022}} together, in that order. The
second is remarkable for how little it takes — one sentence added to a prompt.
Together they make the case for the ability claim about as well as it can be
made.

{{cite:liu2023lost}} covers position effects. It is the one finding about
building prompts with a clean, measured curve behind it.

{{cite:brown2020}} §3 gives the original few-shot framing. It is worth reading
*after* {{cite:min2022}}, so you can see the gap between what was claimed and
what was later shown.

**A note on the rest of the literature.** Prompting has a huge number of
published technique papers and comparatively few controls. When you read one,
the useful question is not what it proposes but what it compared against — and
how that compares to {{eq:prompt-sensitivity}}.

**Where to go next:** {{ch:llm-structured-output}} stops *asking* the model to
produce valid JSON, and starts making invalid JSON impossible to produce.
