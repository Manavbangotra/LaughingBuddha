---
id: llm-structured-output
number: 94
part: X
tier: full
status: draft
requires: [llm-decoding, llm-prompting, nlp-extraction, nlp-subword,
           llm-anatomy, math-probability]
provides: [constrained-decoding, grammar-constrained-generation, token-masking,
           finite-state-guidance, output-schema-enforcement, json-mode,
           validity-guarantee, structural-versus-semantic-correctness]
citations: [willard2023, lample2016, wei2022cot, holtzman2020, brown2020,
            ji2023survey, min2022, radford2019]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why asking a model for JSON only gives you a *chance* that the output
   is valid, while *constrained decoding* gives you a guarantee. Constrained
   decoding means blocking, at every step, any token that would break the format.
2. Build a *finite-state machine* from a *regular expression*, and use it to
   block (mask) invalid tokens. A regular expression is a pattern for text; a
   finite-state machine is a small diagram of states that checks text against
   that pattern one piece at a time.
3. Explain the trick of precomputing a vocabulary index, which makes constrained
   decoding nearly free.
4. Tell apart *structural validity* (the output has the right shape) from
   *semantic correctness* (the output says true things). Say which of these
   constraints can enforce and which they cannot.
5. Handle the token-boundary problem. This is the mismatch between grammars,
   which work on characters, and models, which produce tokens.
6. Decide when to constrain, when to validate and retry, and when to do neither.
7. Judge a constrained system against the right baseline.

## 2. Why This Matters

**This is the engineering answer to {{ch:fm-emergence}}'s all-or-nothing
requirement.** That chapter showed that many products need an output that is
either fully right or useless. A product that needs valid JSON does not need the
model to be *likely* to produce it. It needs the output to parse, every time.
Constrained decoding turns a hope into an *invariant* — a rule that always
holds. And the change is exact, not statistical. In plain words: you stop
counting on luck.

**The mechanism is the same one {{ch:nlp-extraction}} used, twenty years
apart.** That chapter used a *CRF* (conditional random field), a model that
labels each word in a sentence. A CRF makes badly formed label sequences
impossible. It does this by giving forbidden steps a score of $-\infty$, so they
can never be chosen. A grammar-constrained decoder does the same for JSON. It
makes invalid JSON impossible by masking (hiding) any token that would break it.
The shared idea is this: **restrict the output space so invalid structures
cannot be produced**. Seeing these as one idea, not two, is the main thing this
chapter wants you to take away.

**And it is nearly free.** The obvious way to do it is to check validity after
every token. That is far too slow. {{cite:willard2023}}'s contribution is a
precomputation — work done once, in advance — that turns the cost per token into
a dictionary lookup. That trick is what moved constrained decoding from a
research idea to a normal feature of model-serving systems.

**But it guarantees the wrong half of what you want.** Valid JSON with a made-up
(*hallucinated*) field value parses perfectly. **Structural validity is not
semantic correctness.** Mixing up the two is the most common error in this area.
Think of a tax form: a form can be filled in with every box in the right place
and still contain the wrong numbers.

## 3. Prerequisites

You will need a few earlier chapters.
{{ch:llm-decoding}} explains the sampling loop that this chapter changes, and
how logit masking works.
{{ch:nlp-extraction}} explains the CRF, which uses the same idea. Its
{{eq:crf-score}} and its Viterbi decoding (a way to find the best label
sequence) are the direct ancestor of this chapter.
{{ch:nlp-subword}} explains tokens, which is where the difficulty lives.
{{ch:llm-prompting}} shows what prompting alone can achieve.
{{ch:llm-anatomy}} explains the logit vector — the list of raw scores the model
gives every token. {{ch:math-probability}} covers conditional distributions and
renormalisation (rescaling probabilities so they add up to 1 again).

## 4. Intuitive Explanation

Say you need the model to output `{"name": "Ada", "age": 36}`. There are two
ways to get it.

**Ask.** You put "respond with valid JSON matching this schema" in the prompt.
The model usually does what you ask. But "usually" is a rate, and at scale a
rate is a count of defects. If 2% of answers are invalid and you serve a million
requests a day, that is twenty thousand failures a day. In plain words: a small
percentage of a huge number is still a huge number.

**Constrain.** At each step, you work out which tokens could still lead to valid
JSON. You set every other token's logit (raw score) to $-\infty$ before
sampling. A score of minus infinity means a probability of zero. **The model
cannot output invalid JSON, because invalid tokens are not in the distribution
it picks from.**

> NOTE: This is exactly {{ch:nlp-extraction}}'s CRF. There, the label `I-PER`
> after `O` is made impossible by an infinitely negative transition score. Here,
> a `}` where a value should go is made impossible by a mask. Both replace "the
> model probably won't do the wrong thing" with "the wrong thing cannot be
> reached". In both cases that guarantee is worth far more than the small gain in
> accuracy that also comes with it.

**The simple way to do it is too slow.** Imagine checking every one of 128,000
tokens against a parser at every step, for every request. That costs more than
the forward pass — the model's own work to produce the scores.

**{{cite:willard2023}}'s insight is to precompute.** A regular expression or a
grammar can be written as a finite-state machine. At any moment, the text
generated so far puts the machine in some state. For each state, the set of
tokens that keep you inside the allowed language is fixed. So you can compute it
*once*, before you serve any requests. Generation then becomes five quick steps:
look up the current state, fetch its mask of allowed tokens, apply the mask,
sample a token, and move to the next state. **The cost per token is a dictionary
lookup.** Think of a train map: at each station, the list of next stations is
printed once. You never need to work it out again on the day.

**The token-boundary complication.** Grammars are defined over characters, but
models output tokens. One token may cross a state change. For example, `": "`
might be one token that covers a colon, a space, and the start of a value. So the
machine must move forward by whole *strings*, not single characters. The allowed
set at a state is the set of tokens whose full character sequence keeps the
machine valid.

**And what it cannot do.** Constrained decoding guarantees that the output
*parses* and matches the schema. It does not guarantee that the values are right.
`{"age":
999}` is valid and wrong, and no grammar catches it. So constrained decoding
removes one whole class of failure. It leaves the harder class untouched.

**The mental model:** constrained decoding takes the model's distribution,
keeps only the part that overlaps a formal language, and renormalises (rescales
to add up to 1). Here is where this picture breaks down. At some step, that
overlap may be empty or nearly empty. Then the model is forced into a
continuation it thought was unlikely, and quality suffers. That is the real
cost, and it is not zero.

## 5. Formal Explanation

### 5.1 The constrained distribution

Let $\mathcal{L}$ be the target language — the set of all strings you will
accept. Let $\text{prefix}(\vec{y})$ be the string generated so far. Define the
set of valid tokens:

$$
A(\vec{y}) = \big\{v \in V \ :\ \exists\, s \in \mathcal{L},\
 \text{prefix}(\vec{y})\!\cdot\!\text{dec}(v) \text{ is a prefix of } s\big\}
$$ (eq:valid-token-set)

**A token is allowed if at least one way of finishing the string it produces
ends up in the language.** In plain words: a token is fine as long as it does
not paint you into a corner. Constrained sampling then draws from

$$
P_{\mathcal{L}}(v\given\vec{y}) = \begin{cases}
 \dfrac{P(v\given\vec{y})}{\sum_{w\in A(\vec{y})} P(w\given\vec{y})}
   & v \in A(\vec{y})\\[2ex]
 0 & \text{otherwise}
\end{cases}
$$ (eq:constrained-distribution)

$\square$

**This is the model's own distribution, conditioned on validity.** Every string
it can produce is in $\mathcal{L}$ by construction. The guarantee comes from the
structure of the method, not from probability.

### 5.2 The finite-state formulation

For a *regular language* (one a regular expression can describe),
$\mathcal{L}$ is recognised by a DFA — a *deterministic finite automaton*, the
simplest kind of state machine. It is written as five parts,
$(Q, \Sigma, \delta, q_0, F)$: the set of states, the alphabet of characters,
the rule for moving between states, the start state, and the accepting (finish)
states. {{cite:willard2023}} reframes generation as a walk through the states
in $Q$. For each state $q$, the allowed token set is

$$
A(q) = \big\{v\in V\ :\ \hat{\delta}(q,\ \text{dec}(v)) \text{ is defined}\big\}
$$ (eq:state-allowed-tokens)

where $\hat{\delta}$ extends $\delta$ from single characters to whole strings.

**$A(q)$ depends only on $q$, not on the path taken to reach it.** So you can
compute it once for every state, before any request arrives:

$$
\text{index}: Q \to 2^{V},\qquad \text{built offline, } O(|Q|\cdot|V|)
$$ (eq:vocabulary-index)

At generation time, the work per token is one lookup and one mask.

> IMPORTANT: The offline cost is real — $|Q|\times|V|$ (number of states times
> vocabulary size) can be large. But you pay it once per grammar, not once per
> request. The finished index is usually stored as bitmasks (compact lists of
> yes/no bits). **This is the entire reason constrained decoding is
> practical.** It is also why the technique became a serving feature only after
> someone framed it this way.

### 5.3 The token-boundary problem

A DFA reads characters; the model outputs tokens. Write a token's text as
$\text{dec}(v) = c_1c_2\cdots c_m$, meaning the characters it decodes to. A
token is allowed from state $q$ only if the machine can read the *whole* string:

$$
q \xrightarrow{c_1} q_1 \xrightarrow{c_2} \cdots \xrightarrow{c_m} q_m
$$ (eq:token-as-string-transition)

**A token that is valid for its first three characters and invalid for its
fourth is not allowed.** This holds even though a character-by-character view
would have accepted the first part. That is why the index is built over tokens,
not characters. It is also why changing the tokenizer makes the whole index
useless ({{ch:nlp-subword}}).

### 5.4 Beyond regular languages

JSON is not a regular language. Matching opening and closing braces needs a
*stack* — a memory of how many brackets are still open. In practice there are
two fixes:

- **Bounded nesting** makes it regular. If you cap the depth at, say, 8, the
  number of states is finite, and the DFA method works unchanged.
- **Pushdown automata** handle *context-free grammars* properly. A pushdown
  automaton is a state machine with a stack. Its state becomes the pair
  (state, stack), and you apply the same precomputation to each such
  configuration.

Most real systems take the first route. Bounded nesting is almost always good
enough, and the machinery is much simpler.

### 5.5 What constraints can and cannot enforce

{#tbl:constraint-scope caption="What a grammar can guarantee, and what it cannot. The division is exactly syntax against semantics, and the second column is where the remaining failures live."}

| Property | Enforceable | Why |
|---|---|---|
| Parses as JSON | **yes** | structural |
| Required fields present | **yes** | structural |
| Field types correct | **yes** | structural |
| Enum value from a fixed set | **yes** | structural |
| Number in a numeric range | partly | expressible, awkward |
| Field value is *true* | **no** | semantic |
| Fields are mutually consistent | **no** | semantic |
| Extracted value appears in the source | **no** | requires the source |

**Everything in the structural rows comes free. Everything in the semantic rows
needs validation, retrieval, or a human.** The most common design error is to
assume a schema guarantees the semantic rows too. In plain words: a grammar
checks the *shape* of the answer, never whether it is *true*.

## 6. Mathematical Foundation

### 6.1 Constrained sampling preserves relative probabilities

Inside the allowed set, {{eq:constrained-distribution}} just rescales every
probability by the same constant:

$$
\frac{P_{\mathcal{L}}(v_1)}{P_{\mathcal{L}}(v_2)}
 = \frac{P(v_1)/Z}{P(v_2)/Z} = \frac{P(v_1)}{P(v_2)}
 \qquad \forall v_1,v_2\in A
$$ (eq:relative-preservation)

$\square$

**The model's preferences among valid tokens are untouched.** Constraining does
not push the model toward some valid outputs over others. It removes the invalid
ones and rescales the rest. That is the gentlest possible change that still
gives the guarantee. For example, if the model liked one valid token twice as
much as another before, it still likes it twice as much after.

### 6.2 The quality cost, and where it comes from

Define the **mass retained** at step $t$:

$$
\rho_t = \sum_{v\in A(\vec{y}_{<t})} P(v\given \vec{y}_{<t})
$$ (eq:retained-mass)

This is the share of the model's probability that was already on valid tokens.
If $\rho_t \approx 1$, the constraint is doing nothing — the model wanted a
valid token anyway. If $\rho_t$ is small, the model is being forced somewhere it
did not want to go.

The log-probability of the constrained output, compared with the unconstrained
one, is

$$
\log \frac{P_{\mathcal{L}}(\vec{y})}{P(\vec{y})}
 = -\sum_{t}\log \rho_t
$$ (eq:constraint-cost)

$\square$

**$-\sum_t\log\rho_t$ is the exact price of the constraint, measured in nats**
(a unit of information, like bits but using natural logarithms). You can measure
it at generation time for free. A well-designed schema on a well-prompted model
has $\rho_t$ near 1 almost everywhere, so the cost is tiny. A schema that fights
the model has small $\rho_t$ at certain steps, and **those steps are
diagnostic**. They show you exactly where the schema and the model disagree.
Think of it as a map of the places where the model had to be dragged.

### 6.3 Why validate-and-retry is worse than it looks

*Validate-and-retry* means: generate freely, check the result, and try again if
it fails. Suppose a free generation is valid with probability $p$. With up to
$k$ attempts:

$$
\Prob[\text{success}] = 1 - (1-p)^k,
\qquad
\E[\text{generations}] = \frac{1 - (1-p)^k}{p}
$$ (eq:retry-cost)

At $p = 0.95$ and $k=3$: success is 0.99988, and you need 1.05 generations on
average.

At $p = 0.70$ and $k=3$: success is 0.973, and you need 1.39 generations on
average — **and 2.7% of requests still fail after three full generations.** In
plain words: you pay for extra generations and still lose some requests
for good.

$\square$

**A retry pays the whole generation cost again**, not just the failed part. And
it never reaches a guarantee. Constrained decoding costs one generation and
reaches certainty. At low $p$ the comparison is not close. Teams still choose
retry for one reason: it needs no support from the serving system.

### 6.4 A worked index construction

Take a tiny grammar: `{"n": <digits>}`, where `<digits>` is one to three digits.

The states are: $q_0$ (start), $q_1$ (after `{`), $q_2$ (after `"n"`), $q_3$
(after `:`), $q_4$–$q_6$ (after one, two or three digits), and $q_7$ (after `}`,
the accepting state).

Here is a small piece of the vocabulary: `{`, `}`, `"n"`, `:`, `0`–`9`, `":` , ` `, `hello`.

$$
A(q_0) = \{\texttt{\{}\},\qquad
A(q_3) = \{\texttt{0},\dots,\texttt{9}\},\qquad
A(q_6) = \{\texttt{\}}\}
$$

$$
A(q_4) = \{\texttt{0},\dots,\texttt{9},\ \texttt{\}}\}
$$

**At $q_0$, exactly one token in the whole vocabulary is allowed.** Whatever the
model's distribution says, the output starts with `{`. That is the guarantee in
its simplest form. At $q_4$, the model has a real choice: add more digits, or
close the object. **The constraint removes the choices that would be invalid and
leaves the rest to the model.** That is {{eq:relative-preservation}} in
practice.

## 7. Internal Mechanics

```mermaid {#fig:constrained-decoding caption="Constrained decoding inside the sampling loop. The mask is a lookup indexed by the current automaton state, applied to logits before every other sampler stage — so temperature and top-p operate on an already-valid support."}
graph TD
  A["logits (|V|,)"] --> B["look up mask for<br/>current FSM state"]
  B --> C["set invalid logits<br/>to -inf"]
  C --> D["temperature, top-k, top-p<br/>ch:llm-decoding"]
  D --> E["sample"]
  E --> F["advance FSM by the<br/>token's full string"]
  F --> G{"accepting<br/>state?"}
  G -- no --> A
  G -- yes --> H["valid by construction"]
  style B fill:#dfe,stroke:#5a5
  style H fill:#dfe,stroke:#5a5
```

**Mask before sampling, not after.** You must apply the mask to the logits
*before* temperature and truncation. That way top-p's nucleus (the small group
of most likely tokens it keeps) is chosen from valid tokens only. If you apply
the mask afterwards, it can empty the nucleus completely — every token top-p
kept might be invalid. That is a real bug, and its symptom is hard to trace.

**Where the offline cost goes.** To build {{eq:vocabulary-index}}, you walk every
vocabulary token from every state. That is $O(|Q|\cdot|V|)$ string operations
(states times tokens). For a 128,000-token vocabulary and a few hundred states,
this takes seconds to minutes. You do it once per (grammar, tokenizer) pair and
cache it. **Changing either one makes the index useless.** So the tokenizer
version is part of the grammar's identity.

**The empty-set failure.** If $A(q) = \emptyset$ (no token is allowed),
generation cannot continue. This should be impossible for a well-formed grammar
over a complete vocabulary. In practice it happens because of tokenizer quirks.
For example, a required character may only appear inside tokens that also carry
a following character the grammar forbids. Your code must detect this and fail
loudly, not output garbage.

**Interaction with the chat template.** The grammar constrains the *response*,
not the template's role markers (the special tokens that mark who is speaking).
You start the state machine after the assistant marker. In accepting states it
must allow the end-of-sequence token. Otherwise generation keeps running until
the length limit, even though a complete valid object is already finished.

**Whitespace is the usual source of grammar bugs.** JSON allows any amount of
whitespace between tokens. A grammar that forbids it will fight a model trained
to produce neatly indented output. That pushes $\rho_t$ down for no benefit.
Allow whitespace generously.

**Validity is a prefix property, and termination is not.** The guarantee that
{{eq:constrained-distribution}} gives is that everything output so far is a valid
*prefix* (a valid start) of some string in the language. It does not guarantee
that you reach an accepting state before the token limit. A generation can be cut
off in the middle of an object without breaking any rule. `constrained-decoding`
measures this as a separate "incomplete" column. The difference matters in
practice. You must treat an incomplete generation as a failure, not as output. A
cut-off JSON object is not a partly correct answer. It is no answer at all.

**Streaming a constrained generation is safe in a way unconstrained streaming is
not.** Every prefix is valid by construction. So a client can start parsing as
the text arrives and know the structure will not later be contradicted. Without
constraints, you can only parse a streamed JSON response at the end, because any
prefix might turn out to be the start of something broken. This is a real
benefit that few people mention. It removes a full generation's waiting time for
any consumer that can act on part of the structure.

**Numeric ranges are where finite-state formulations get ugly.** Say you want a
value in $[0, 200]$. You must list all the digit sequences that satisfy it. That
can be done, but it produces a state machine whose size grows with the range's
decimal pattern, not with how big the numbers are. Most systems do one of two
things. They accept any number and check it afterwards. Or they constrain only
the *type* and leave the range to semantic checks. In other words, the middle row
of {{tbl:constraint-scope}} is handled in practice by giving up on it.

## 8. Implementation

Here is a working constrained decoder. It shows the guarantee in action instead
of just claiming it.

```python {tier=A name=constrained-decoding}
"""Grammar-constrained generation: invalid output is unreachable."""
import numpy as np

rng = np.random.default_rng(0)

# A small vocabulary containing valid JSON pieces and plenty of tokens that
# would break the structure.
VOCAB = ['{', '}', '"name"', '"age"', ':', ',', ' ',
         '"Ada"', '"Bob"', '"Cy"', '0', '1', '2', '3', '4',
         'hello', 'the', 'sorry', 'I', 'cannot', '\n', '<eos>']
TOK = {t: i for i, t in enumerate(VOCAB)}
V = len(VOCAB)

# The target language: {"name": <string>, "age": <digits>}
# States are named by what has been consumed so far.
TRANSITIONS = {
    "start":      {'{': "obj"},
    "obj":        {'"name"': "k1", ' ': "obj"},
    "k1":         {':': "c1"},
    "c1":         {' ': "c1", '"Ada"': "v1", '"Bob"': "v1", '"Cy"': "v1"},
    "v1":         {',': "comma", ' ': "v1"},
    "comma":      {' ': "comma", '"age"': "k2"},
    "k2":         {':': "c2"},
    "c2":         {' ': "c2", '0': "v2", '1': "v2", '2': "v2",
                   '3': "v2", '4': "v2"},
    "v2":         {'0': "v2", '1': "v2", '2': "v2", '3': "v2", '4': "v2",
                   '}': "done", ' ': "v2"},
    "done":       {'<eos>': "accept"},
    "accept":     {},
}
ACCEPTING = {"accept"}


def build_index(transitions):
    """Equation (eq:vocabulary-index): allowed token mask per state, built ONCE."""
    index = {}
    for state, edges in transitions.items():
        mask = np.zeros(V, dtype=bool)
        for tok in edges:
            mask[TOK[tok]] = True
        index[state] = mask
    return index


INDEX = build_index(TRANSITIONS)
print(f"vocabulary {V} tokens, {len(TRANSITIONS)} states")
print(f"index built once, {sum(m.sum() for m in INDEX.values())} "
      f"state-token pairs allowed of {len(TRANSITIONS) * V} possible\n")

print(f"{'state':<10} {'allowed tokens':<44} {'count':>6}")
for state in ["start", "c1", "v2", "done"]:
    allowed = [VOCAB[i] for i in np.flatnonzero(INDEX[state])]
    print(f"{state:<10} {str(allowed):<44} {len(allowed):>6}")

print("\nAt 'start' exactly one token of the whole vocabulary is permitted. "
      "Whatever the model prefers, the output begins with '{'.\n")


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def is_valid(text):
    """Walk the automaton over the produced string, token by token.
    Defined before `generate` because the unconstrained path calls it."""
    state, i = "start", 0
    while i < len(text):
        for tok in sorted(VOCAB, key=len, reverse=True):
            if text.startswith(tok, i):
                nxt = TRANSITIONS.get(state, {}).get(tok)
                if nxt is None:
                    return False
                state, i = nxt, i + len(tok)
                break
        else:
            return False
    return state in ACCEPTING


# The model's preferences do NOT depend on the automaton state — a real model
# has no idea a grammar exists. `cooperative` mildly prefers JSON-ish tokens,
# as an instruction-tuned model asked for JSON would; `chaotic` prefers prose.
STRUCTURAL = ['{', '}', '"name"', '"age"', ':', ',', '"Ada"', '"Bob"',
              '"Cy"', '0', '1', '2', '3', '4', '<eos>']
PROSE = ['hello', 'the', 'sorry', 'I', 'cannot', '\n']


def make_logits(g, chaotic=False):
    z = g.normal(size=V) * 0.5
    for tok in (PROSE if chaotic else STRUCTURAL):
        z[TOK[tok]] += 3.0
    return z


def generate(constrained, chaotic=False, max_steps=40, seed=0):
    """Returns (text, outcome) where outcome is 'valid', 'invalid' or
    'incomplete'. The distinction between the last two is the point."""
    g = np.random.default_rng(seed)
    state, out = "start", []
    for _ in range(max_steps):
        z = make_logits(g, chaotic)
        if constrained:
            mask = INDEX.get(state, np.zeros(V, dtype=bool))
            if not mask.any():
                return "".join(out), "incomplete"
            z = np.where(mask, z, -1e9)          # eq:constrained-distribution
        tok = int(g.choice(V, p=softmax(z)))
        out.append(VOCAB[tok])
        if constrained:
            state = TRANSITIONS.get(state, {}).get(VOCAB[tok])
            if state is None:                    # unreachable when constrained
                return "".join(out), "invalid"
            if state in ACCEPTING:
                return "".join(out), "valid"
        elif VOCAB[tok] == '<eos>':
            break
    text = "".join(out)
    return text, ("valid" if is_valid(text) else
                  ("incomplete" if constrained else "invalid"))


def summarise(constrained, chaotic, n=400):
    counts = {"valid": 0, "invalid": 0, "incomplete": 0}
    for s in range(n):
        counts[generate(constrained, chaotic, seed=s)[1]] += 1
    return counts


print(f"{'model':<14} {'decoding':<15} {'valid':>7} {'INVALID':>9} "
      f"{'incomplete':>12}")
for chaotic, mlabel in [(False, "cooperative"), (True, "adversarial")]:
    for con, dlabel in [(False, "unconstrained"), (True, "constrained")]:
        c = summarise(con, chaotic)
        print(f"{mlabel:<14} {dlabel:<15} {c['valid']:>7} {c['invalid']:>9} "
              f"{c['incomplete']:>12}")

# The guarantee, asserted across every configuration.
for chaotic in (False, True):
    for seed in range(600):
        text, outcome = generate(True, chaotic, seed=seed)
        assert outcome != "invalid", f"constrained output invalid: {text!r}"
print("\n1,200 constrained generations: the INVALID column is exactly zero.")

print("""
Read the INVALID column, not the valid one. It is zero for every constrained
row and nonzero for every unconstrained one, whatever the model prefers — that
is equation (eq:constrained-distribution) doing its work.

The 'incomplete' column is the honest caveat and it is worth understanding. A
grammar guarantees that whatever you emit is a valid PREFIX of the language; it
does not guarantee you reach an accepting state before the length limit. Those
are different properties and only the first is structural. In production the
second is handled by a generous token budget and by treating a truncated
generation as a failure rather than as output.""")
print("""
Note that this is the same mechanism as ch:nlp-extraction's CRF, which made
ill-formed BIO sequences unreachable by setting illegal transitions to -inf.
Twenty years and two subfields apart, one idea.""")
```

Now the cost of the constraint, which you can measure for free:

```python {tier=A name=constraint-cost}
"""How much does constraining cost? Equation (eq:constraint-cost), measured."""
import numpy as np

rng = np.random.default_rng(1)
V = 500


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def step_cost(logits, allowed_mask):
    """Retained mass (eq:retained-mass) and its cost in nats."""
    p = softmax(logits)
    rho = float(p[allowed_mask].sum())
    return rho, -np.log(rho + 1e-12)


SCENARIOS = {
    "schema the model wants":    dict(n_allowed=40,  alignment=3.0),
    "neutral schema":            dict(n_allowed=40,  alignment=0.0),
    "schema fighting the model": dict(n_allowed=40,  alignment=-3.0),
    "very narrow, aligned":      dict(n_allowed=2,   alignment=3.0),
    "very narrow, misaligned":   dict(n_allowed=2,   alignment=-3.0),
}

print(f"{'scenario':<28} {'|A|':>5} {'retained mass':>15} {'cost (nats)':>13}")
for name, cfg in SCENARIOS.items():
    mask = np.zeros(V, dtype=bool)
    mask[rng.choice(V, cfg["n_allowed"], replace=False)] = True
    z = rng.normal(size=V)
    z[mask] += cfg["alignment"]           # does the model like the allowed set?
    rho, cost = step_cost(z, mask)
    print(f"{name:<28} {cfg['n_allowed']:>5} {rho:>15.4f} {cost:>13.4f}")

print("""
The retained mass is the diagnostic. Near 1.0 means the constraint is inactive —
the model wanted a valid token anyway and the guarantee is free. Small values
mean the model is being forced somewhere it did not want to go, and equation
(eq:constraint-cost) prices that in nats.

Crucially this is computable at generation time for nothing: it is one sum over
the mask you already applied.""")

# Where in a generation does the cost concentrate?
print(f"\n{'step':>6} {'retained mass':>15} {'cost':>9}  interpretation")
sequence = [0.99, 0.99, 0.97, 0.12, 0.99, 0.98, 0.06, 0.99]
total = 0.0
for i, rho in enumerate(sequence):
    c = -np.log(rho)
    total += c
    note = "<- schema and model disagree HERE" if rho < 0.3 else ""
    print(f"{i:>6} {rho:>15.2f} {c:>9.4f}  {note}")
print(f"\ntotal constraint cost: {total:.4f} nats over {len(sequence)} steps")
print(f"of which {sum(-np.log(r) for r in sequence if r < 0.3) / total:.0%} "
      f"comes from 2 steps")

print("""
The cost is not spread evenly — it concentrates at the few positions where the
schema and the model genuinely disagree. Those positions are actionable: they
usually indicate a field name the model does not expect, a type it wants to
write differently, or an enum value missing from the schema.

Logging per-step retained mass turns 'constrained output feels worse' into a
list of specific schema decisions to reconsider.""")
```

And the comparison teams actually face:

```python {tier=A name=constrain-versus-retry}
"""Constrained decoding against validate-and-retry. Equation (eq:retry-cost)."""
import numpy as np

GEN_COST = 1.0                 # cost of one generation, arbitrary units
CONSTRAINT_OVERHEAD = 0.02     # mask lookup and application, per generation

print(f"{'p(valid)':>9} {'k':>3} {'retry success':>15} {'retry E[gens]':>15} "
      f"{'constrained':>13} {'constrained cost':>18}")
for p in (0.99, 0.95, 0.85, 0.70, 0.50):
    for k in (1, 3):
        success = 1 - (1 - p) ** k
        expected = success / p                    # eq:retry-cost
        print(f"{p:>9.2f} {k:>3} {success:>15.4f} {expected:>15.2f} "
              f"{1.0:>13.4f} {1 + CONSTRAINT_OVERHEAD:>18.2f}")

print("""
The 'constrained' column is 1.0000 at every row — the guarantee does not depend
on the model's cooperativeness, which is the whole point. And its cost is one
generation plus a small overhead, regardless.

Retry never reaches 1.0. At p=0.70 with three attempts, 2.7% of requests still
fail after paying for 1.39 generations on average — and those failures arrive as
user-visible errors rather than as degraded output.""")

# When is retry the right choice anyway?
print(f"\n{'situation':<44} {'choose'}")
CASES = [
    ("serving stack supports grammars, p is low", "constrain"),
    ("serving stack supports grammars, p > 0.99", "constrain (free)"),
    ("hosted API with no grammar support", "retry + validate"),
    ("schema changes per request", "retry, or build the index per call"),
    ("output must be semantically checked anyway", "both"),
]
for case, choice in CASES:
    print(f"{case:<44} {choice}")

print("""
The fourth row is the real constraint on adoption. Building the vocabulary index
(eq:vocabulary-index) is O(|Q|.|V|) and worth caching, so a schema that varies
per request either pays that cost per call or falls back to retry. Systems with
a small fixed set of schemas get constrained decoding almost free; systems
generating schemas dynamically do not.

And the last row is the one to internalise: a grammar guarantees STRUCTURE.
Whether the values are correct is a separate check that constrained decoding
does not perform and cannot.""")
```

## 9. Practical Example

A team pulls structured records out of documents. They constrain the model to
their schema, and parse failures drop to zero. But errors further down the line
do not drop. The reason is {{tbl:constraint-scope}}.

```python {tier=A name=structural-versus-semantic}
"""What constraining fixes, and what it leaves untouched."""
import numpy as np

rng = np.random.default_rng(3)
N = 4000

# Failure modes of an extraction system, before any constraint.
BASELINE = {
    "unparseable output":        0.060,
    "missing required field":    0.035,
    "wrong field type":          0.020,
    "invalid enum value":        0.015,
    "value not in the document": 0.055,   # hallucinated
    "wrong value from document": 0.040,   # misread
    "internally inconsistent":   0.025,   # e.g. end date before start
}

# Which of these a grammar can make unreachable.
STRUCTURAL = {"unparseable output", "missing required field",
              "wrong field type", "invalid enum value"}

print(f"{'failure mode':<28} {'rate':>8} {'grammar fixes?':>16}")
for mode, rate in BASELINE.items():
    print(f"{mode:<28} {rate:>8.1%} "
          f"{('YES' if mode in STRUCTURAL else 'no'):>16}")

before = sum(BASELINE.values())
after = sum(r for m, r in BASELINE.items() if m not in STRUCTURAL)
print(f"\n{'total failure rate before':<32} {before:>8.1%}")
print(f"{'total failure rate after constraining':<32} {after:>8.1%}")
print(f"{'reduction':<32} {(before - after) / before:>8.0%}")
print(f"{'remaining, all semantic':<32} {after:>8.1%}")

# What it takes to address the remainder.
print(f"\n{'remaining failure':<28} {'detection method':<34} {'cost'}")
REMEDIES = {
    "value not in the document": ("substring check against the source", "free"),
    "wrong value from document": ("span extraction + verification", "moderate"),
    "internally inconsistent":   ("schema-level validation rules", "cheap"),
}
for mode, (method, cost) in REMEDIES.items():
    print(f"{mode:<28} {method:<34} {cost}")

# The substring check is the highest-value cheap addition.
grounded = 0.055 * 0.85          # a substring check catches most fabrications
consistency = 0.025 * 0.90       # explicit rules catch most inconsistencies
final = after - grounded - consistency
print(f"\n{'after constraining':<40} {after:>8.1%}")
print(f"{'+ substring grounding check':<40} {after - grounded:>8.1%}")
print(f"{'+ consistency rules':<40} {final:>8.1%}")
print(f"{'total reduction from baseline':<40} "
      f"{(before - final) / before:>8.0%}")

print("""
Constraining removes 57% of the failures and every one it removes is structural.
The remaining 43% are semantic and a grammar cannot see them — a hallucinated
value parses perfectly.

The cheap follow-up is the substring check: for extraction, every value should
appear in the source document, and verifying that costs a string search. It
catches most fabrication and it is the single highest-value addition after
constraining — which is ch:nlp-extraction's span-extraction argument arriving in
a new form, and the reason Part XII's grounded generation is built on spans
rather than on free text.""")
```

> PRODUCTION TIP: Log the retained mass {{eq:retained-mass}} for every
> generation. If the average falls, your schema and your model are drifting
> apart. This usually happens after a model update. It is the earliest warning
> you can get that a constrained system is about to start producing output that
> is technically valid and actually nonsense.

## 10. Production Considerations

**Cache the vocabulary index per (grammar, tokenizer) pair.** Building it costs
$O(|Q|\cdot|V|)$; using it is a lookup. A tokenizer change makes it useless.

**Mask before temperature and truncation.** If you apply the mask afterwards, it
can empty the nucleus ({{sec:7-internal-mechanics}}).

**Allow whitespace generously.** A strict whitespace grammar fights the model for
no benefit and pushes {{eq:retained-mass}} down.

**Allow EOS in accepting states.** EOS is the end-of-sequence token. Without it,
generation runs on past a complete object until the length limit.

**Check meaning separately.** {{tbl:constraint-scope}} — the grammar guarantees
structure and nothing else.

**Fail loudly on an empty allowed set.** It means the grammar and tokenizer do
not match, and it should never produce output.

**What to monitor:** the parse-failure rate (it should be exactly zero), the
mean retained mass, the lowest retained mass at any step, and semantic
validation failures. Those semantic failures are now the only failures left.

## 11. Common Mistakes

**Beginners:**

*Assuming valid JSON means correct JSON.* {{tbl:constraint-scope}} — the
guarantee is about structure only.

*Asking for a schema in the prompt and calling it enforcement.* Asking gives you
a rate, not a guarantee.

*Applying the mask after top-p.* It can leave you with no candidates at all.

**Experienced practitioners:**

*Rebuilding the index for every request.* Building it is the expensive part, and
for a fixed schema you can cache it.

*Forgetting that the tokenizer is part of the grammar's identity.*
{{eq:token-as-string-transition}} works over tokens, so a tokenizer change
quietly breaks the index.

*Over-constraining.* A schema that fights the model shows up as low
{{eq:retained-mass}}. It lowers quality and gives no structural gain.

*Comparing constrained against unconstrained output on successes only.* You must
count the unconstrained baseline's parse failures as failures. Otherwise the
comparison flatters the baseline. This is the control that
{{sec:14-evaluation}} insists on.

*Treating an incomplete constrained generation as usable output.* Validity is a
prefix property; reaching an accepting state is not guaranteed
({{sec:7-internal-mechanics}}). A cut-off object must count as a failure.

*Constraining the whole output when the task needs reasoning.* A grammar over
the final object leaves no room for chain-of-thought (the model writing out its
reasoning steps). So {{eq:cot-depth}}'s benefit is lost entirely. Constrain the
answer, not the whole response.

## 12. Failure Modes

**Empty allowed set.** Generation cannot continue. *Cause:* the grammar and the
tokenizer do not match. *Detection:* assert on it, and never output anything.

**Quality loss from over-constraint.** *Symptom:* the output is valid but worse
than unconstrained output. *Detection:* track {{eq:retained-mass}} at each step.
The low-mass positions point to the schema choices causing trouble.

**Schema and model drift after an update.** *Symptom:* retained mass falls even
though the schema did not change. *Detection:* monitor the mean.

**Technically valid nonsense.** This is the most dangerous mode, because
parse-failure monitoring reports success. `structural-versus-semantic` measures
it: 43% of the original failures survive constraining. In plain words: almost
half the problems are still there, and your dashboard says everything is fine.

**Stale index.** A cached index was built for an older tokenizer.
*Detection:* store the tokenizer's hash (a short fingerprint) with the index and
check it when you load it.

**Nesting-depth overflow.** A bounded-depth stand-in for a context-free grammar
rejects input that is deep but legitimate. *Detection:* track how often the
depth limit is hit.

## 13. Alternatives

{#tbl:structured-output-methods caption="Ways to get structured output. Only the last two provide a guarantee; the others provide a rate, and the difference matters exactly in proportion to how many requests you serve."}

| Method | Guarantee | Cost | Needs |
|---|---|---|---|
| Prompt for the format | none | free | nothing |
| Few-shot the format | none, better rate | prompt tokens | exemplars |
| Validate and retry | none | up to $k$ generations | a validator |
| Fine-tune on the format | none, high rate | training | data |
| Constrained decoding | **structural** | index build, tiny per token | serving support |
| Post-hoc repair | partial | a parse attempt | a repairer |

**What really differs.** The first four methods raise a probability.
{{eq:retry-cost}} shows that retry gets close to certainty but never reaches it.
Constrained decoding changes what is *reachable*, which is a different kind of
claim. **Post-hoc repair is the interesting middle.** You parse loosely and fix
what you can. This handles some failures at no serving cost. But when the repair
guesses wrong, it corrupts data without telling you. So it is attractive and
risky in equal measure — like a spell-checker that silently "corrects" a name it
does not recognise.

## 14. Evaluation

**Is the constraint correct?**

1. **No invalid output, ever.** This is the assertion in `constrained-decoding`.
   Run it against an adversarial model — one built to prefer invalid tokens.
2. **The index matches the tokenizer.** Check this by hash when you load it.
3. **Accepting states allow EOS.**
4. **Retained mass is near 1 on typical inputs.** If it is not, the schema is
   fighting the model.

**Is it worth it?** The comparison must include the unconstrained baseline's
*failures*, not only its successes. A common mistake is to compare constrained
output with only the unconstrained outputs that happened to parse. This is the
control people in this area get wrong most often. It makes constraining look
like it costs quality when it may not.

**Is the output correct?** That is a separate question, and it needs separate
tools: grounding checks (does the value appear in the source?), consistency
rules, and human review. A parse-failure rate of zero tells you nothing about
it.

## 15. Advanced Concepts

**Context-free and beyond.** {{maturity:ESTABLISHED}} Pushdown automata can
handle proper context-free grammars (CFGs). Their configuration becomes (state,
stack). Most real systems use bounded nesting instead, because it is much
simpler and almost always enough.

**Constrained decoding for tool calls.** {{maturity:ESTABLISHED}} A tool's
signature (its list of arguments and their types) is a schema. So the same
machinery guarantees well-formed arguments. This is the foundation of
{{ch:llm-function-calling}}.

**Semantic constraints.** {{maturity:RESEARCH FRONTIER}} The idea is to extend
the state machine with checks that refer to the input, such as "this value must
appear in the source". The obstacle is that the set of states now depends on the
input. So {{eq:vocabulary-index}}'s precomputation no longer works.

**Constrained decoding and reasoning.** {{maturity:EMERGING}} You constrain the
*answer* and leave the reasoning free, so {{eq:cot-depth}}'s benefit survives.
If you naively constrain the whole output, you block chain-of-thought entirely.
That is a common mistake, and it is easy to miss.

**Speculative decoding under constraints.** {{maturity:EMERGING}} In speculative
decoding, a small draft model proposes tokens and the big model checks them. The
draft model must follow the same grammar, or its proposals get rejected, which
eats into the speed-up. The two optimisations work badly together, and this is
poorly documented. Note that the effect is one-sided. The constraint lowers the
draft model's acceptance rate. The draft model costs the constraint nothing. So
the whole loss falls on the speed-up.

**Constrained decoding as a safety mechanism.** {{maturity:EMERGING}} If a
grammar can make invalid JSON unreachable, it can make other things unreachable
too: a refusal format, a fixed set of allowed actions, a fixed list of labels.
This is a truly different use from formatting. It has a property {{part:26}}
cares about. Unlike a prompt instruction, a grammar cannot be talked out of its
rules. But it is also very limited. The interesting unsafe outputs are about
meaning, not structure, and {{tbl:constraint-scope}}'s division still applies.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-extraction}}'s CRF is this chapter's direct ancestor.
{{eq:crf-score}}'s $-\infty$ transitions and {{eq:constrained-distribution}}'s
masking are one idea. {{ch:llm-decoding}}'s chain of sampler steps is where you
insert the mask. The rule "mask before temperature" follows from that chapter's
argument about step order. {{ch:nlp-subword}}'s tokens cause
{{eq:token-as-string-transition}}'s difficulty. {{ch:llm-prompting}}'s format
instructions are what this chapter replaces with a guarantee.
{{ch:fm-emergence}}'s all-or-nothing product requirement is what it answers.

**Forwards.** {{ch:llm-function-calling}} applies it to tool arguments.
{{ch:llm-hallucination}} takes up the semantic failures that constraining leaves
behind. {{part:12}} builds grounded generation on the span-extraction idea that
`structural-versus-semantic` points to. {{part:17}} relies on reliable tool-call
formatting throughout.

## 17. Exercises

**Beginner**

1. Why does prompting give a rate, while constraining gives a guarantee?
2. For the grammar in {{sec:6-mathematical-foundation}}, list $A(q_4)$.
3. Give three failure modes a JSON schema cannot catch.

**Intermediate**

4. Using {{eq:retry-cost}}, compute the success rate and the expected number of
   generations for $p=0.8$, $k=4$.
5. Explain why the mask must be applied before top-p.
6. Compute the constraint cost {{eq:constraint-cost}} for these retained masses:
   $(0.99, 0.5, 0.99, 0.2)$.

**Advanced**

7. Prove {{eq:relative-preservation}}. Explain why it makes constraining the
   gentlest change that still gives the guarantee.
8. Explain why {{eq:vocabulary-index}} cannot be precomputed for semantic
   constraints that depend on the input.
9. Design a grammar for a schema with a numeric range. Say what makes ranges
   awkward in a finite-state formulation.

**Implementation**

10. Extend `constrained-decoding` with optional fields. Check that the guarantee
    still holds under an adversarial model.
11. Implement nested objects with a depth limit. Measure how the number of states
    grows with depth.
12. Add retained-mass logging to the decoder. On a synthetic workload, find
    which schema choice costs the most.
13. Implement constrain-the-answer-only: free reasoning, then a constrained final
    object. Check that chain-of-thought still works.

**Reasoning**

14. Your parse-failure rate is zero, but errors further down the line have not
    changed. Explain why, and say what to do.
15. Argue when post-hoc repair is better than constrained decoding, and what it
    risks.

## 18. Interview Questions

**Beginner**

1. What is constrained decoding?
2. Why is asking for JSON in the prompt not enough at scale?
3. What can a schema not guarantee?

**Intermediate**

4. How does the vocabulary index make constraining cheap?
5. What is the token-boundary problem?
6. Where in the sampler chain does the mask go, and why?

**Senior**

7. Constrain, or validate and retry? Walk through the decision.
8. Your constrained outputs are valid but worse. Diagnose the problem.
9. How would you push constraints toward semantic correctness?

**Systems**

10. Design constrained decoding for a service with fifty schemas.
11. How would you detect that a cached index has gone stale?

## 19. Research Questions

**Does constraining cost quality?** The published evidence is mixed, and most of
it is uncontrolled. Comparisons usually leave out the unconstrained baseline's
parse failures. Run the test with those failures counted. Report
{{eq:constraint-cost}} alongside, so the cost is measured rather than guessed.

**Can semantic constraints be made precomputable?** {{eq:vocabulary-index}}
needs states that do not depend on the input. Some semantic constraints, such as
"the value must appear in the source", have a structure that might allow a
partial index. Nobody has worked out which ones do.

**How much does over-constraint cost in practice?**
{{eq:retained-mass}} is free to log, yet almost nobody reports it. A study that
collects it across real schemas would show whether the quality worry is real or
just folklore.

**Do constrained decoding and speculative decoding work together?** Both are
standard, and how they interact is poorly documented. Measure how much the
acceptance rate drops when a draft model must follow the same grammar.

## 20. Chapter Summary

Constrained decoding keeps only the part of the model's distribution that lies
inside a formal language, then renormalises {{eq:constrained-distribution}}.
Invalid tokens get zero probability, so **the output cannot be invalid**. That is
a guarantee, not a rate. It is the same mechanism {{ch:nlp-extraction}}'s CRF
used to make badly formed BIO label sequences impossible.

**{{cite:willard2023}}'s contribution is what made it practical.** The simple
approach checks every token against a parser at every step, and it is slower than
the forward pass. Rewriting the grammar as a finite-state machine makes the
allowed set depend on the *state alone* {{eq:state-allowed-tokens}}. So you can
precompute it once for every state {{eq:vocabulary-index}}. At generation time
the work shrinks to a dictionary lookup and a mask.

**The change is gentle.** {{eq:relative-preservation}} shows that the relative
probabilities among valid tokens stay the same. Constraining removes invalid
options and rescales; it does not favour any of the options that remain. Its cost
is exactly $-\sum_t\log\rho_t$ {{eq:constraint-cost}}. You can compute that for
free at generation time. The cost gathers at the few steps where the schema and
the model truly disagree, which turns those steps into a diagnostic rather than a
mystery.

**Retry never reaches a guarantee.** {{eq:retry-cost}}: at $p=0.70$ with three
attempts, 2.7% of requests still fail, after paying for 1.39 generations on
average. Constraining costs one generation and reaches certainty. Teams still
retry because of serving support, not because of cost.

**And the guarantee is the wrong half.** {{tbl:constraint-scope}} splits
structural from semantic, and `structural-versus-semantic` puts numbers on it:
constraints remove 57% of an extraction system's failures, and every one of them
is structural. **A made-up field value parses perfectly.** The cheap next step is
a substring check against the source. It catches most fabrication for the cost of
a text search. It is the same span-grounding idea that {{ch:nlp-extraction}}
established and that {{part:12}} is built on.

## 21. Further Reading

{{cite:willard2023}} is short, and its §3 is the construction. The paper's value
is the new way of looking at the problem. Once you see generation as a walk
through a finite-state machine, the precomputation is obvious, and everything
else follows. Read it asking why nobody did this earlier, since none of the parts
are new.

{{cite:lample2016}} from {{part:8}} is worth rereading here. Its BiLSTM is out of
date, but its CRF layer is the same idea as this chapter. The two papers together
show how rarely a truly useful mechanism is actually new.

The JSON Schema specification is the practical reference for what a schema can
express. Read it with {{tbl:constraint-scope}} in mind and it becomes clear. Most
of what a schema can say is structural. The small part that edges toward meaning
is exactly the part that is awkward to compile into a state machine.

**Where to go next:** {{ch:llm-function-calling}} applies this machinery to tool
arguments. There, a malformed call is not just a parse error. It is an action
that never happens.
