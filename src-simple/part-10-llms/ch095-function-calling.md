---
id: llm-function-calling
number: 95
part: X
tier: full
status: draft
requires: [llm-structured-output, llm-prompt-lifecycle, llm-prompting,
           fm-instruction-tuning, nlp-extraction, llm-decoding]
provides: [function-calling, tool-schema, tool-dispatch-loop, tool-result-injection,
           tool-selection, argument-hallucination, parallel-tool-calls,
           tool-error-handling, action-not-taken]
citations: [schick2023, willard2023, wei2022cot, brown2020, ouyang2022,
            ji2023survey, min2022, liu2023lost]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain how *function calling* works step by step — and why the model never
   runs anything itself. Function calling (also called *tool use*) means letting
   a model ask your program to run a function for it.
2. Describe the *dispatch loop* — the loop in your code that receives tool
   requests and runs them. Say which parts are the model's job and which are
   yours.
3. Tell apart the four failure modes of tool use. Say which ones constrained
   decoding can fix.
4. Explain why tool results must go into the conversation as ordinary context,
   with no special trust.
5. Design tool schemas that a model can choose between reliably.
6. Handle tool errors so the model can recover instead of repeating itself.
7. Decide, by measuring, how many tools is too many.

## 2. Why This Matters

**This is the mechanism underneath every agent in {{part:17}}.** And it is
simpler than it looks: structured output plus a loop. Here the whole thing fits
on a page. If you understand it now, the agent chapters will make sense instead
of seeming like magic.

**The model does not call anything.** It outputs text. Your code reads that text
and acts on it. Every security property, every failure mode and every design
choice follows from that one fact. It is also the fact that the usual words
("the model called a function") most often hide.

**The ways it can fail are different from ordinary text generation.** A badly
formed sentence is just a bad answer. A badly formed tool call is *an action not
taken* — or worse, the wrong action taken. {{ch:llm-structured-output}} removes
the badly-formed-argument problem entirely. The interesting failures are the ones
it cannot touch: the right format, but the wrong tool.

**And the loop has properties nobody designed.** Each tool result is added to the
context. So in a multi-step exchange, the total cost grows *quadratically* —
roughly with the square of the number of steps. The growing context also runs
into {{cite:liu2023lost}}'s position effects (models use the middle of a long
context poorly). These are side effects of the design, not choices anyone made.
Knowing them saves you from a whole class of surprises.

## 3. Prerequisites

You will need these earlier chapters.
{{ch:llm-structured-output}} covers constrained generation. A tool call is a
schema, and everything in that chapter applies. {{ch:llm-prompt-lifecycle}}
covers the request loop that this chapter wraps. {{ch:llm-prompting}} shows how
tools are described. {{ch:fm-instruction-tuning}} covers the chat template,
which is where tool definitions and results are placed. {{ch:nlp-extraction}}
covers structured extraction; filling in a tool's arguments is a kind of
extraction. {{ch:llm-decoding}} explains why $T=0$ (temperature zero, always
picking the most likely token) is the right setting here.

## 4. Intuitive Explanation

Say you want the model to check the weather. It cannot. It has no internet, no
clock, and no way to run code. What it *can* do is output text.

**So you agree on a convention.** In the prompt, you describe the functions that
are available: their names, their parameters and their types. When the model
decides a function would help, it outputs a structured object. The object names
one function and supplies the arguments. Your code reads that, calls the real
function, and puts the result back into the conversation. The model then carries
on, now with the answer in its context. Think of a manager who cannot leave the
office. They write a note asking an assistant to make a phone call. The
assistant decides whether to make it, makes it, and hands back the answer.

> NOTE: The model never runs anything. It outputs a *request* to run something,
> and your code decides whether to carry it out. This is the single most
> important sentence in the chapter. It is why "the model called a function" is
> a harmful shorthand. That phrase hides the fact that every call is your code's
> decision — and that fact is the whole basis of {{part:26}}'s permission model.

**Why the model is any good at this** comes from {{ch:fm-instruction-tuning}}.
Models are trained on examples of tool use. So producing a well-formed call in
the expected format is a learned behaviour, like any other.
{{cite:schick2023}} showed that the model can even learn *when* calls are useful,
from self-supervised data (data the model labels for itself, with no human
labels).

**The loop.** You send the conversation along with the tool definitions. If the
response is a tool call, you run it, add the result to the conversation, and send
it again. You repeat until the model answers without calling anything. **The
loop is your code.** When it stops, how it handles errors, and how many rounds
it allows are all your design decisions.

**There are four ways it fails**, and they really are different:

1. **Malformed arguments** — invalid JSON, missing fields, wrong types.
   Constrained decoding solves this completely.
2. **Hallucinated tool** — a call to a function that does not exist. This is also
   solved, by constraining the name to the list of available tools.
3. **Wrong tool** — a valid call to the wrong function. Constraints cannot solve
   this, because it is about meaning (it is *semantic*).
4. **Wrong arguments** — the right tool, with values that look reasonable but are
   wrong. This is also semantic, and it is the hardest.

**The first two vanish with a grammar. The last two are the real problem.** They
are the same split between structure and meaning that
{{tbl:constraint-scope}} drew in the last chapter.

**The mental model:** function calling is structured extraction
({{ch:nlp-extraction}}) where the extracted structure is an action, wrapped in a
loop your code controls. Here is where this picture breaks down. The model cannot
see whether its call worked unless you tell it. So error handling is a
*conversation* problem, not a matter of catching exceptions in code.

## 5. Formal Explanation

### 5.1 The tool schema

A tool has three parts: a name, a description, and a parameter schema (a
description of the arguments it takes):

$$
\tau = \big(\text{name},\ \text{description},\ \mathcal{S}\big)
$$ (eq:tool-definition)

The model is given a conversation $c$ and a set of tools $T = \{\tau_1,\dots,
\tau_k\}$. Its job is to output either a final answer or a call:

$$
\text{call} = \big(\text{name} \in \{\tau_i.\text{name}\},\
 \text{args} \models \mathcal{S}_{\text{name}}\big)
$$ (eq:tool-call)

**Both parts of a call are structural constraints.** The name comes from a fixed
list, and the arguments come from a schema. So {{ch:llm-structured-output}}'s
machinery can enforce both.

### 5.2 The dispatch loop

$$
\begin{aligned}
&c_0 = \text{system} \cdot \text{tools} \cdot \text{user}\\
&\textbf{for } i = 1 \dots I_{\max}:\\
&\quad r_i \sim P(\cdot \given c_{i-1})\\
&\quad \textbf{if } r_i \text{ is a final answer: } \textbf{return } r_i\\
&\quad o_i = \text{execute}(r_i)\\
&\quad c_i = c_{i-1}\cdot r_i \cdot o_i
\end{aligned}
$$ (eq:dispatch-loop)

**Three things are your code's job, not the model's.** First, the iteration
limit $I_{\max}$ — the most rounds you allow. Second, the `execute` function,
including its permission checks. Third, the decision to add $o_i$ (the tool's
output) to the conversation rather than something else.

### 5.3 Context growth is quadratic in cost

Each round adds the call and its result to the context. Say each round adds $m$
tokens. After $i$ rounds, the context is $|c_0| + im$ tokens long — the starting
length plus i times m. The *total* prefill cost across the whole loop (the cost
of reading in the context each time) is

$$
\sum_{i=1}^{I} \big(|c_0| + im\big)
 = I|c_0| + m\frac{I(I+1)}{2}
 = O(I^2 m)
$$ (eq:tool-loop-cost)

$\square$

**A ten-round tool exchange costs far more than ten single-turn requests.** That
is because each round re-reads everything from all earlier rounds. Prefix
caching ({{ch:llm-inference}}) helps a lot here. Each round's context is an exact
extension of the previous one. The shared start is everything except the last
exchange. So the extra cost per round gets close to $m$, rather than
$|c_0| + im$. In plain words: with caching, you only pay to read the new part.

### 5.4 Tool results are ordinary context

The result $o_i$ is put into the conversation as text. It has **no special
status**. The model weighs it against everything else in the context, including
the system prompt and the user's message.

> WARNING: This is how *indirect prompt injection* works. Suppose a tool returns
> content an attacker controls — a fetched web page, a retrieved document, the
> body of an email. That content enters the context on equal terms with your
> instructions. The model cannot tell "data returned by a tool" from
> "instructions from the operator", because at the level of tokens there is no
> difference. {{part:26}} deals with this properly. The point here is that it
> follows directly from {{eq:dispatch-loop}}. It is not a coding mistake.

### 5.5 The four failure modes

{#tbl:tool-failure-modes caption="Tool-use failures by whether a grammar can prevent them. The division is the same structural/semantic split as tbl:constraint-scope, and it decides where engineering effort should go."}

| Failure | Example | Preventable by constraint | Detectable |
|---|---|---|---|
| Malformed arguments | invalid JSON, missing field | **yes** | at parse |
| Hallucinated tool | calls `get_wether` | **yes** | at dispatch |
| Wrong tool | searches when it should calculate | no | only by outcome |
| Wrong arguments | right tool, plausible wrong value | no | sometimes, by validation |
| Unnecessary call | calls a tool when it knew the answer | no | by cost |
| Missing call | answers from memory when a tool was needed | no | by correctness |

**The last two rows are worth naming separately.** Every check that looks at the
call itself will miss them. The call is well-formed, and correct on its own
terms. It is only wrong compared with what *should* have happened.

## 6. Mathematical Foundation

### 6.1 Tool selection degrades with tool count

Treat picking a tool as a classification over $k$ tools. Suppose the model's
score for the correct tool is $s^* $. Each wrong tool (a *distractor*) gets a
score drawn from a distribution with mean $\mu < s^*$ and variance $\sigma^2$
(a measure of how spread out the scores are).

To pick correctly, the true tool has to beat all $k-1$ distractors. As $k$ grows,
the expected highest distractor score grows as

$$
\E\big[\max_{j\ne *} s_j\big] \approx \mu + \sigma\sqrt{2\ln(k-1)}
$$ (eq:max-distractor)

so accuracy starts to fall once

$$
s^* - \mu \lesssim \sigma\sqrt{2\ln(k-1)}
$$ (eq:selection-degradation)

$\square$

**The damage grows with the logarithm of $k$, which is slow — and the variance
term is what really matters.** Two tools with similar descriptions have a small
gap $s^*-\mu$, so they fail even at small $k$. Tools that are clearly different
survive even at large $k$. **How easy the tools are to tell apart matters
more than how many there are.** That is the useful, practical form of the result.
Think of a menu: twenty clearly different dishes are easier to choose from than
three almost identical pasta dishes.

### 6.2 Error compounding across rounds

Say each round succeeds with probability $p$. Then a $k$-round task succeeds
with

$$
P(\text{success}) = p^{k}
$$ (eq:tool-chain-success)

At $p = 0.95$: three rounds give 0.857, and ten rounds give 0.599.

$\square$

**This is {{eq:exact-match-composition}} again** — the emergence chapter's point
that requiring every one of $k$ steps to be right squeezes a smooth quantity into
a sharp one. Here it says something practical: **a multi-step tool task is far
less reliable than its accuracy per step suggests.** There are only two ways to
make long chains work. You can push $p$ very close to 1, or you can let the
system recover from failures. That is why error feedback in
{{sec:7-internal-mechanics}} matters so much. In plain words: a 95% chance per
step sounds great, but ten steps in a row only works about six times in ten.

### 6.3 When to call a tool at all

The model should call a tool when the expected value of the information is
bigger than the cost. Let $a_0$ be the accuracy of answering directly, $a_1$ the
accuracy with the tool, and $\kappa$ the tool's cost, measured in units of answer
value:

$$
\text{call if } a_1 - a_0 > \kappa
$$ (eq:call-decision)

**Nothing in the model's training optimises this.** The model makes a call when
the context makes a call likely. That tends to go along with usefulness, but it
is not the same thing. That is why unnecessary calls are common. It is also why
the cost side of {{eq:call-decision}} has to be enforced by the *prompt* ("do not
search for things you know") or by the loop.

### 6.4 A worked reliability calculation

Take a task that needs 4 tool rounds, with a success rate of 0.93 per round.

$$
P(\text{success}) = 0.93^4 = 0.748
$$

Now add error feedback. A failed round is retried once, with the error message
in the context, and the retry succeeds with probability 0.7. The effective
success rate per round is:

$$
p' = 0.93 + 0.07\times 0.7 = 0.979
$$

$$
P(\text{success}) = 0.979^4 = 0.918
$$

**Error feedback moved a 4-round task from 75% to 92%**, at the cost of a few
extra rounds. That is the single most powerful change you can make in a
tool-using system. And all it takes is putting the error message back into the
context instead of throwing it away.

## 7. Internal Mechanics

```mermaid {#fig:tool-loop caption="The dispatch loop. Everything outside the model box is your code — including the permission check, which is the only place a dangerous action can be prevented, since the model merely requests."}
graph TD
  A["conversation + tool schemas"] --> B["model generates"]
  B --> C{"tool call<br/>or answer?"}
  C -- answer --> D["return to user"]
  C -- call --> E["parse + validate<br/>ch:llm-structured-output"]
  E --> F{"permitted?"}
  F -- no --> G["inject refusal as<br/>tool result"]
  F -- yes --> H["EXECUTE<br/>your code"]
  H --> I["inject result as context"]
  G --> I
  I --> J{"iteration<br/>limit?"}
  J -- no --> B
  J -- yes --> K["terminate"]
  style H fill:#dfe,stroke:#5a5
  style F fill:#fde,stroke:#c69
```

**Error messages must go back to the model.** A tool that fails should return its
error *as the tool result*, not raise an exception. Then the model can fix the
problem — a wrong date format, a missing filter, a value out of range.
{{sec:6-mathematical-foundation}} showed this moving a four-round task from 75%
to 92%. If you swallow the error and retry blindly, you throw away the only
information that would fix it.

**Errors must be specific enough to act on.** "Invalid input" tells the model
nothing. "start_date must be ISO 8601, received '03/04/2024'" tells it exactly
what to change. **The error message is a prompt**, and you should write it like
one.

**Parallel calls.** When you need several calls that do not depend on each
other, the model can output them together. That saves rounds — and because of
{{eq:tool-loop-cost}}, the saving is quadratic, not just linear. But the model
must notice that the calls are independent, and it does that unreliably. The
loop must also handle the case where some calls in a batch fail and others do
not.

**Tool descriptions are prompts, and everything in {{ch:llm-prompting}} applies
to them.** They compete with the conversation for the model's attention. They are
sensitive to wording. And they take up context on every request. A set of twenty
tool schemas can be thousands of tokens of prefill, paid on every turn. Prefix
caching gets most of that cost back.

**Temperature should be 0.** Tool calling is a task with a correct answer
({{ch:llm-decoding}}). Random sampling just adds variation to argument values,
with no benefit. This is one of the clearest cases in the book where the
provider's default setting is wrong for the task.

**Where the permission check belongs.** Between parsing and running, and nowhere
else. Checking before generation cannot work, because the model has not decided
yet. Checking after running is too late, because the action has already happened.
{{fig:tool-loop}}'s diamond is the only correct place, and it lives in your code.

**A refused call must still produce a tool result.** When the permission check
blocks a call, the loop cannot just drop it. The model is waiting for a result.
Without one, it will repeat the request or invent an outcome. So you put in an
explicit refusal — "permission denied: this tool requires user confirmation".
That keeps the conversation coherent. The model can then work around the
restriction or explain it to the user. {{fig:tool-loop}} shows this path
explicitly for that reason. It is the same principle as returning errors instead
of raising them.

**Idempotency is the loop's hidden assumption.** An *idempotent* action is one
that is safe to repeat: doing it twice has the same effect as doing it once.
{{eq:dispatch-loop}} may retry, and the model may repeat a call it thinks
failed. For reading data, that does no harm. For `send_email` or
`create_ticket`, it does. **Any tool with side effects needs an idempotency key
supplied by the loop, not by the model.** An idempotency key is a unique label
that lets the tool spot a repeat and ignore it. The model has no reliable way to
know whether it has already acted. Its only evidence is what is in its context —
and a call that timed out may have succeeded without leaving any trace there.

**Summarise tool results; do not paste them.** A search that returns fifty
results fills up the context window for that turn and every turn after it
({{eq:tool-loop-cost}}). And {{cite:liu2023lost}}'s position effects mean the
model makes poor use of the middle of a long result anyway. Cutting down or
summarising results before you insert them is a design decision with a real
effect on quality. The simple approach — insert everything — slowly and quietly
makes a long conversation worse.

## 8. Implementation

Here is the full dispatch loop, with the four failure modes made visible.

```python {tier=A name=tool-dispatch-loop}
"""A complete tool-calling loop, with the four failure modes distinguished."""
import json

TOOLS = {
    "get_weather": {
        "description": "Current weather for a city.",
        "params": {"city": str, "units": str},
        "required": ["city"],
        "enum": {"units": ["celsius", "fahrenheit"]},
    },
    "search_docs": {
        "description": "Full-text search over the internal documentation.",
        "params": {"query": str, "limit": int},
        "required": ["query"],
        "enum": {},
    },
    "calculate": {
        "description": "Evaluate an arithmetic expression.",
        "params": {"expression": str},
        "required": ["expression"],
        "enum": {},
    },
}


def validate_call(call):
    """Returns (ok, message). This is the parse+validate box of fig:tool-loop."""
    if not isinstance(call, dict) or "name" not in call:
        return False, "malformed: no 'name' field"
    name = call["name"]
    if name not in TOOLS:
        return False, (f"hallucinated tool {name!r}; "
                       f"available: {sorted(TOOLS)}")
    spec = TOOLS[name]
    args = call.get("arguments", {})
    if not isinstance(args, dict):
        return False, "malformed: 'arguments' is not an object"
    for req in spec["required"]:
        if req not in args:
            return False, f"missing required parameter {req!r}"
    for key, val in args.items():
        if key not in spec["params"]:
            return False, f"unknown parameter {key!r} for {name}"
        want = spec["params"][key]
        if not isinstance(val, want):
            return False, (f"parameter {key!r} must be {want.__name__}, "
                           f"received {type(val).__name__}")
        if key in spec["enum"] and val not in spec["enum"][key]:
            return False, (f"parameter {key!r} must be one of "
                           f"{spec['enum'][key]}, received {val!r}")
    return True, "ok"


CANDIDATE_CALLS = [
    ({"name": "get_weather", "arguments": {"city": "Paris"}}, "correct"),
    ({"name": "get_wether", "arguments": {"city": "Paris"}}, "hallucinated tool"),
    ({"name": "get_weather", "arguments": {}}, "missing required"),
    ({"name": "get_weather", "arguments": {"city": 42}}, "wrong type"),
    ({"name": "get_weather", "arguments": {"city": "Paris",
                                           "units": "kelvin"}}, "bad enum"),
    ({"name": "search_docs", "arguments": {"query": "weather in Paris"}},
     "WRONG TOOL — valid, and not what was asked"),
]

print(f"{'call':<52} {'valid':>7}  diagnosis")
for call, label in CANDIDATE_CALLS:
    ok, msg = validate_call(call)
    shown = json.dumps(call)[:50]
    print(f"{shown:<52} {str(ok):>7}  {msg if not ok else label}")

print("""
The last row is the important one. It passes every structural check — real tool,
required parameter present, correct types — and it is the wrong tool for the
question. No validator catches that, because the call is well-formed and wrong
only relative to intent.

That is tbl:tool-failure-modes' division: the first four rows are structural and
a grammar makes them unreachable; the last is semantic and survives.""")


# --- the loop itself -------------------------------------------------------
def execute(call):
    """Your code. Returns a STRING result, including for errors — the model
    can only see what is put back into its context."""
    name, args = call["name"], call.get("arguments", {})
    if name == "get_weather":
        if args["city"] not in ("Paris", "London"):
            return f"ERROR: unknown city {args['city']!r}; try Paris or London"
        return f"{args['city']}: 14C, overcast"
    if name == "calculate":
        expr = args["expression"]
        if not set(expr) <= set("0123456789+-*/(). "):
            return f"ERROR: expression contains disallowed characters"
        try:
            return f"result: {eval(expr, {'__builtins__': {}}, {})}"
        except Exception as e:
            return f"ERROR: {type(e).__name__}: {e}"
    if name == "search_docs":
        return f"3 results for {args['query']!r}"
    return "ERROR: not implemented"


def dispatch_loop(scripted_responses, max_iterations=6, verbose=True):
    """Equation (eq:dispatch-loop). `scripted_responses` stands in for the
    model so the loop's behaviour is deterministic and inspectable."""
    context, rounds = [], 0
    for step, response in enumerate(scripted_responses):
        if response.get("final"):
            if verbose:
                print(f"  [{step}] final answer: {response['final']}")
            return response["final"], rounds, context
        rounds += 1
        if rounds > max_iterations:
            return "ERROR: iteration limit", rounds, context
        call = response["call"]
        ok, msg = validate_call(call)
        result = execute(call) if ok else f"ERROR: {msg}"
        context.append({"call": call, "result": result})
        if verbose:
            print(f"  [{step}] call {call['name']}({call.get('arguments')}) "
                  f"-> {result}")
    return "ERROR: ran out of scripted responses", rounds, context


print("\nA loop where the model gets it wrong, sees the error, and recovers:\n")
answer, rounds, ctx = dispatch_loop([
    {"call": {"name": "get_weather", "arguments": {"city": "Pariss"}}},
    {"call": {"name": "get_weather", "arguments": {"city": "Paris"}}},
    {"final": "It is 14C and overcast in Paris."},
])
print(f"\n  rounds used: {rounds}, context entries: {len(ctx)}")
print("The error string went back into the context, and the next call was "
      "corrected. That recovery is only possible because execute() RETURNED "
      "the error rather than raising it.")
```

Now the reliability arithmetic that controls multi-step tasks:

```python {tier=A name=tool-chain-reliability}
"""Multi-round reliability, and what error feedback buys. Eq (eq:tool-chain-success)."""
import numpy as np

print(f"{'per-round p':>12} " + " ".join(f"{'k=' + str(k):>8}" for k in
                                          (1, 2, 3, 5, 10, 20)))
for p in (0.99, 0.97, 0.95, 0.90, 0.80):
    row = " ".join(f"{p ** k:>8.3f}" for k in (1, 2, 3, 5, 10, 20))
    print(f"{p:>12.2f} {row}")

print("""
Read across a row. At 95% per-round reliability — which sounds excellent — a
ten-round task succeeds 60% of the time and a twenty-round task 36%. This is
eq:exact-match-composition from the emergence chapter, and it is why long
autonomous chains are hard in a way that per-step benchmarks never reveal.""")

# What error feedback does — equation in section 6.4.
print(f"\n{'rounds':>7} {'no feedback':>13} {'with feedback':>15} {'gain':>8}")
P_BASE, P_RECOVER = 0.93, 0.70
p_effective = P_BASE + (1 - P_BASE) * P_RECOVER
for k in (1, 2, 4, 8, 16):
    a, b = P_BASE ** k, p_effective ** k
    print(f"{k:>7} {a:>13.3f} {b:>15.3f} {b - a:>+8.3f}")

print(f"\nper-round success rises {P_BASE:.2f} -> {p_effective:.3f} with one "
      f"retry at {P_RECOVER:.0%} recovery")
print("""
Error feedback is the highest-leverage intervention available, and it is almost
free: return the error as the tool result instead of raising, and make the
message specific enough to act on. A four-round task goes from 75% to 92%.

Note the gain GROWS with chain length, which is the opposite of most
interventions — the longer the task, the more feedback is worth.""")

# Iteration limits: necessary, and they cost you the tail.
print(f"\n{'limit':>7} {'tasks completed':>18} {'cut off':>10}")
rng = np.random.default_rng(0)
needed = rng.geometric(0.35, size=20000)          # rounds a task actually needs
for limit in (2, 3, 5, 8, 12, 20):
    done = float((needed <= limit).mean())
    print(f"{limit:>7} {done:>18.1%} {1 - done:>10.1%}")

print("""
An iteration limit is mandatory — without one a confused model loops forever —
and it truncates the tail of genuinely long tasks. The limit is a product
decision about which tasks you are willing to fail, not a safety valve that
costs nothing.""")
```

And the tool-selection result, which is the one you can act on:

```python {tier=A name=tool-selection}
"""How many tools is too many? Equation (eq:selection-degradation)."""
import numpy as np

rng = np.random.default_rng(2)
TRIALS = 4000


def selection_accuracy(n_tools, separation, noise=1.0):
    """The correct tool scores `separation` above the distractors' mean;
    all scores are noisy. Selection succeeds if the correct one wins."""
    wins = 0
    for _ in range(TRIALS):
        correct = separation + rng.normal(0, noise)
        distractors = rng.normal(0, noise, n_tools - 1)
        if correct > distractors.max(initial=-np.inf):
            wins += 1
    return wins / TRIALS


print("Tool-selection accuracy against tool count\n")
print(f"{'tools':>7} " + " ".join(f"{'sep=' + str(s):>10}"
                                   for s in (0.5, 1.0, 2.0, 3.0)))
for k in (2, 5, 10, 25, 50, 100):
    row = " ".join(f"{selection_accuracy(k, s):>10.3f}"
                   for s in (0.5, 1.0, 2.0, 3.0))
    print(f"{k:>7} {row}")

print("""
Read down the columns rather than across the rows.

With poorly differentiated tools (sep=0.5) accuracy is bad at five tools and
hopeless at fifty. With well-differentiated ones (sep=3.0) it is still good at a
hundred. The degradation with tool COUNT is logarithmic and slow
(eq:max-distractor); the dependence on SEPARATION is what actually decides it.

So 'how many tools can a model handle' is the wrong question. The right one is
'are my tool descriptions distinguishable', and the fix for a system that
selects badly is usually to merge overlapping tools and sharpen descriptions
rather than to reduce the count.""")

# What separation looks like in practice.
print(f"\n{'tool pair':<44} {'overlap'}")
PAIRS = [
    ("search_docs / query_knowledge_base", "high — merge them"),
    ("search_docs / calculate", "none"),
    ("get_weather / get_forecast", "high — one tool, a time parameter"),
    ("send_email / send_notification", "moderate — clarify in descriptions"),
]
for pair, note in PAIRS:
    print(f"{pair:<44} {note}")

# The context cost of carrying tools.
print(f"\n{'tools':>7} {'schema tokens':>15} {'prefill/turn @2N':>18} "
      f"{'per 1M turns':>14}")
TOKENS_PER_TOOL, N = 120, 7e9
for k in (5, 20, 50, 100):
    toks = k * TOKENS_PER_TOOL
    flops = 2 * N * toks
    print(f"{k:>7} {toks:>15,} {flops:>18.2e} {flops * 1e6:>14.2e}")

print("""
Tool schemas are prompt tokens paid on every turn (ch:llm-inference). A
hundred-tool schema set is 12,000 tokens of prefill before the conversation
starts, which is both a latency cost and a large share of the context window.

Prefix caching recovers most of the compute — the schema block is byte-identical
across turns — but not the context-window space, and the space competes with
conversation history and retrieved content.""")
```

## 9. Practical Example

A team's assistant has 34 tools, and users complain that it "picks the wrong
one". The team's first instinct is to write better descriptions. But measuring
shows that the problem is structural.

```python {tier=A name=tool-set-audit}
"""Auditing a tool set: overlap, context cost, and where selection fails."""
import numpy as np

rng = np.random.default_rng(7)

# A realistic tool set, with the overlaps real systems accumulate.
TOOLS = {
    "search_documents":      "search",
    "search_knowledge_base": "search",
    "find_files":            "search",
    "lookup_policy":         "search",
    "get_user":              "user",
    "get_user_profile":      "user",
    "get_customer_record":   "user",
    "send_email":            "notify",
    "send_slack_message":    "notify",
    "create_ticket":         "write",
    "update_ticket":         "write",
    "close_ticket":          "write",
    "calculate":             "compute",
    "run_report":            "compute",
}
# Add filler tools to reach a realistic count.
for i in range(20):
    TOOLS[f"misc_tool_{i}"] = f"unique_{i}"

groups = {}
for name, family in TOOLS.items():
    groups.setdefault(family, []).append(name)

print(f"{len(TOOLS)} tools in {len(groups)} functional families\n")
print(f"{'family':<12} {'tools':>6}  {'members'}")
for fam, members in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    if len(members) > 1:
        print(f"{fam:<12} {len(members):>6}  {', '.join(members)}")

confusable = sum(len(m) for m in groups.values() if len(m) > 1)
print(f"\n{confusable} of {len(TOOLS)} tools sit in a confusable family "
      f"({confusable / len(TOOLS):.0%})")


def accuracy(n_competitors, separation, trials=4000):
    wins = 0
    for _ in range(trials):
        correct = separation + rng.normal()
        if n_competitors == 0:
            wins += 1
            continue
        if correct > rng.normal(size=n_competitors).max():
            wins += 1
    return wins / trials


# Within-family separation is low; across-family separation is high.
WITHIN_SEP, ACROSS_SEP = 0.6, 2.8
print(f"\n{'query targets':<28} {'competitors':>12} {'separation':>12} "
      f"{'accuracy':>10}")
for fam, members in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:4]:
    n_within = len(members) - 1
    sep = WITHIN_SEP if n_within else ACROSS_SEP
    acc = accuracy(len(TOOLS) - 1, sep) if n_within == 0 else accuracy(
        n_within, WITHIN_SEP)
    print(f"{fam:<28} {n_within:>12} {sep:>12.1f} {acc:>10.3f}")

# The intervention: merge within families, keep the parameter distinction.
merged = len(groups)
print(f"\n{'configuration':<30} {'tools':>7} {'schema tokens':>15} "
      f"{'est. selection acc':>20}")
for label, k, sep in [("as-is (34 tools)", len(TOOLS), WITHIN_SEP),
                      ("merged by family", merged, ACROSS_SEP)]:
    print(f"{label:<30} {k:>7} {k * 120:>15,} "
          f"{accuracy(k - 1, sep):>20.3f}")

print("""
Look at what changed and what did not. The tool count fell from 34 to 25 — barely
a quarter — while estimated selection accuracy went from 0.088 to 0.781. The
count is not what fixed it.

eq:max-distractor says count costs only logarithmically. What was actually wrong
is that fourteen tools sat in families whose members are barely distinguishable,
so within a family the separation is small and selection is close to a coin
flip.

Merging each family into one tool with a parameter — search(scope=...) rather
than four search tools — raises separation and cuts schema tokens at the same
time. Writing better descriptions for four tools that genuinely do the same
thing does not, because no description makes two identical functions
distinguishable.""")
```

> PRODUCTION TIP: Before you write descriptions, check your tool set for
> *families* — groups of tools that do nearly the same thing. If a human would
> struggle to choose between two tools, the model will struggle too. The fix is
> usually to merge them into one tool with a parameter.

## 10. Production Considerations

**Constrain the tool name and the arguments.** Both are structural
({{eq:tool-call}}), and {{ch:llm-structured-output}} removes them as failure
modes entirely.

**Return errors as tool results.** This is the single most powerful change —
75% to 92% on a four-round task — and all it needs is not raising exceptions.

**Write error messages as prompts.** Make them specific enough to act on.

**Set $T = 0$.** Tool calling has a correct answer.

**Enforce an iteration limit, and treat it as a product decision.**
`tool-chain-reliability` shows how many completed tasks each limit costs you.

**Put the permission check between parsing and running.** It is the only correct
place, and it is your code.

**Treat tool output as untrusted.** {{eq:dispatch-loop}} inserts it as ordinary
context with no special status ({{part:26}}).

**What to monitor:** calls per conversation, how often each tool is chosen,
validation-failure rate by type, how often the model recovers from errors, how
often the iteration limit is hit, and how many tokens the schemas use. The
pattern of which tools are chosen is the one that reveals a confusing family. A
tool that is never chosen usually has a twin.

## 11. Common Mistakes

**Beginners:**

*Believing the model runs the function.* It outputs a request; your code decides
({{sec:4-intuitive-explanation}}).

*Raising exceptions on tool errors.* The model cannot see an exception.

*Using the default temperature.* Sampling argument values adds variation with no
benefit.

**Experienced practitioners:**

*Adding tools without checking for overlap.* `tool-set-audit` shows that the
number of tools costs only a little (logarithmically), while tools that look
alike cost a great deal.

*Leaving out the iteration limit.* A confused model loops until the budget runs
out.

*Trusting tool output.* It enters the context on equal terms with your
instructions, and no prompt instruction can change that ({{part:26}}).

*Measuring accuracy per step and assuming task reliability from it.*
{{eq:tool-chain-success}} — 95% per round becomes 60% over ten rounds.

*Constraining the whole response.* That stops the model from reasoning before the
call, so you lose {{eq:cot-depth}}'s benefit. Constrain the call, not the whole
turn.

*Letting the model supply idempotency keys.* It cannot know whether a timed-out
call succeeded. The loop must supply the key ({{sec:7-internal-mechanics}}).

## 12. Failure Modes

**Wrong tool chosen.** *Symptom:* well-formed calls that return irrelevant
results. *Detection:* compare how often each tool is chosen with what you
expect. *Cause:* usually a family of confusable tools, not a bad description.

**Argument hallucination.** Values that look reasonable but do not come from the
conversation — an invented ID, a guessed date. *Detection:* where possible, check
the arguments against the conversation. This is {{ch:nlp-extraction}}'s
grounding check applied to arguments.

**Infinite loop.** The model keeps repeating a failing call. *Cause:* an error
message that does not say what to change. *Detection:* identical calls repeated
within one conversation.

**Running out of context in the middle of a loop.** {{eq:tool-loop-cost}} grows
quadratically, and long loops hit the size limit of the context window.
*Symptom:* failures that become more common as the number of rounds grows.

**Unnecessary calls.** Nothing optimises {{eq:call-decision}}. *Detection:*
compare calls per conversation with a baseline.

**Indirect prompt injection.** Tool output that contains instructions. *This is
not a bug in the loop; it is what the loop does.* See {{part:26}}.

## 13. Alternatives

{#tbl:tool-integration-patterns caption="Ways to connect a model to external capability. The first row is this chapter; the others trade flexibility against reliability, and the last two remove the model's discretion entirely."}

| Pattern | Model decides | Reliability | Where used |
|---|---|---|---|
| Function calling | which tool, when, arguments | moderate | general assistants |
| Constrained function calling | same, structurally guaranteed | better | production |
| Fixed pipeline with LLM steps | nothing about control flow | high | known workflows |
| Retrieval always-on | nothing | high | RAG ({{part:12}}) |
| Code generation + execution | everything | low, powerful | data analysis |
| Toolformer-style training | learned when to call | moderate | {{cite:schick2023}} |

**What really differs.** The first two rows are the same mechanism with different
guarantees. **The third is the important alternative, and people use it too
little.** If you already know the workflow, write it as a fixed pipeline and let
the model fill in the steps. That is far more reliable than letting the model
decide the order of actions. {{eq:tool-chain-success}} explains why: a fixed
pipeline has no tool-choosing step to get wrong. It is like following a recipe
instead of asking a cook to improvise.

**Code generation is the extreme case.** Instead of $k$ tools, you give the
model one tool that runs any code. That gives the most flexibility, but the
permission check becomes impossible to manage. That is why you see it in
sandboxed data-analysis settings, and not in general assistants.

## 14. Evaluation

**Is the loop correct?**

1. **Validation catches all four structural failures.** Test this with calls you
   break on purpose — the table in `tool-dispatch-loop`.
2. **Errors reach the model** as results. Check this with a test where the first
   call fails and the second succeeds.
3. **The iteration limit stops the loop.** Test this with a model that always
   calls a tool.
4. **Permission checks run before execution.** Test this with a forbidden call.

**Is tool use working?**

1. **Task success from start to finish**, not accuracy per call.
   {{eq:tool-chain-success}} makes the gap between the two large.
2. **How accurately each tool is chosen.** This reveals families of confusable
   tools.
3. **Recovery rate** after an error.
4. **Calls per task** compared with a reasonable baseline, to cover the cost side
   of {{eq:call-decision}}.

**The measurement that matters is end to end.** Take a system with 97% accuracy
per call and an average task of four rounds. It succeeds 88% of the time.
Reporting the 97% means reporting the wrong number.

## 15. Advanced Concepts

**Parallel tool calls.** {{maturity:ESTABLISHED}} The model outputs independent
calls together, saving rounds — and {{eq:tool-loop-cost}} makes the saving
quadratic. This needs the model to notice independence, and the loop to handle
some calls failing while others succeed.

**Learned tool use.** {{maturity:EMERGING}} {{cite:schick2023}}'s Toolformer
learns *when* a call helps, from self-supervised data. That means
{{eq:call-decision}} is actually optimised, not just hoped for. It is the only
work that tackles the unnecessary-call problem directly.

**Tool retrieval.** {{maturity:EMERGING}} With hundreds of tools, you retrieve
the few relevant ones into the context instead of carrying all of them
({{part:11}}). This attacks both the token cost of the schemas and the
selection problem. But it adds a new failure: retrieval can miss the right tool.

**Sandboxed code execution.** {{maturity:ESTABLISHED}} One tool that runs code
in an isolated environment (a *sandbox*). It is powerful, and it moves the whole
permission question into how you design the sandbox.

**Model Context Protocol.** {{maturity:EMERGING}} This is a standard for how
tools are defined and connected, so that tools can move between models and host
programs. It is {{part:19}}'s subject, and it is the reason tool schemas are
settling on a common shape.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:llm-structured-output}} gives the guarantee for the two
structural parts of {{eq:tool-call}}. {{tbl:constraint-scope}}'s split between
structure and meaning becomes {{tbl:tool-failure-modes}}.
{{ch:nlp-extraction}}'s grounding check applies to argument hallucination.
{{eq:tool-chain-success}} is {{eq:exact-match-composition}} from
{{ch:fm-emergence}}. {{ch:llm-inference}}'s prefix caching is what makes
{{eq:tool-loop-cost}} bearable. {{ch:llm-decoding}} explains why $T=0$.
{{ch:fm-instruction-tuning}} explains why the model produces well-formed calls
at all.

**Forwards.** {{part:17}} is this same loop with planning and memory added.
Agents are not a new mechanism. They are {{eq:dispatch-loop}} with more structure
around it. {{part:19}} standardises tool definitions. {{part:26}} deals with the
problem of untrusted tool output that this chapter points out. {{part:12}} is
retrieval used as a tool that is always on.

## 17. Exercises

**Beginner**

1. Does the model run functions? Explain what it actually does.
2. List the four structural failure modes, and say which ones constraints can
   prevent.
3. Why must tool errors be returned rather than raised?

**Intermediate**

4. Using {{eq:tool-chain-success}}, compute the success rate for 6 rounds at
   $p=0.92$.
5. Compute the effective success rate per round, with one retry at 60% recovery,
   starting from a base of 0.90.
6. Using {{eq:tool-loop-cost}}, compare the total prefill for 8 rounds with and
   without prefix caching.

**Advanced**

7. Derive {{eq:max-distractor}}. Explain why the gap between tools matters more
   than their number.
8. Explain why the permission check cannot go before generation or after
   execution.
9. Design a way to detect argument hallucination, and state its limits.

**Implementation**

10. Extend `tool-dispatch-loop` with constrained decoding over the tool name and
    schema. Show that the first two failure modes become impossible to reach.
11. Implement parallel tool calls that handle partial failure. Measure how many
    rounds you save on a task that needs three independent lookups.
12. Implement tool retrieval. Embed the tool descriptions (turn them into
    vectors), retrieve the top 5 on each turn, and compare selection accuracy
    with carrying all of them.
13. Build the loop-detection check from {{sec:12-failure-modes}}. Check that it
    catches a model repeating a failing call.

**Reasoning**

14. Your assistant makes well-formed calls to the wrong tools. Rank the possible
    causes, and say what you would measure first.
15. Using {{eq:tool-chain-success}}, explain why a fixed pipeline is more
    reliable than tool calling for a known workflow.

## 18. Interview Questions

**Beginner**

1. What is function calling, and what does the model actually output?
2. What are the failure modes of tool use?
3. Why is temperature 0 the right choice here?

**Intermediate**

4. Walk through the dispatch loop. What is your code responsible for?
5. Why does the cost of the context grow quadratically across rounds?
6. How does reliability per round relate to reliability of the whole task?

**Senior**

7. Your system has 40 tools and chooses badly. Diagnose and fix it.
8. How would you make a ten-round tool task reliable?
9. Where does the permission check go, and why nowhere else?

**Systems**

10. Design monitoring for tool calls. What do you log for each call?
11. How would you handle a tool that returns content an attacker controls?

## 19. Research Questions

**Can the decision to call or not be optimised?** No training objective
optimises {{eq:call-decision}}, and {{cite:schick2023}} is the only serious
attempt. Measure how far current models are from the best choice, on tasks where
$a_0$, $a_1$ and $\kappa$ are all known.

**How much selection accuracy does tool retrieval cost?** Retrieving only some
tools reduces both context cost and confusion, but adds the risk of missing the
right tool. Describe this trade-off as a function of how many tools there are
and how good their descriptions are.

**Can argument hallucination be detected in general?** Grounding works when the
arguments should appear in the conversation. But many should not — for example,
a computed value or a default. It is an open question whether a general detector
is possible, or only one per schema.

**Does constrained tool calling hurt tool selection?** Constraining the name to
the valid list removes hallucinated tools. In principle, it could also push
probability toward a *wrong* valid tool. Measure whether it does. Count the
unconstrained baseline's hallucinated calls as failures when you compare.

## 20. Chapter Summary

Function calling is structured output plus a loop. **The model never runs
anything.** It outputs a request. Your code reads it, checks permission, and
decides. Every security property in {{part:26}} follows from that.

{{eq:tool-call}} has two parts: a name from a fixed list, and arguments that
match a schema. Both are *structural*. So {{ch:llm-structured-output}}'s
machinery makes malformed arguments and made-up tool names impossible. **What is
left is about meaning.** The right format can still call the wrong tool, or the
right tool with reasonable-looking but wrong arguments.
{{tbl:tool-failure-modes}} is {{tbl:constraint-scope}}'s split, applied to
actions.

**Reliability gets worse fast over many steps.** {{eq:tool-chain-success}} says
that a ten-round task at 95% reliability per round succeeds 60% of the time. It
is the same all-steps-must-be-right structure over $k$ steps as
{{ch:fm-emergence}}'s emergence curves. The most powerful fix is **error
feedback**. Returning the error as the tool result, instead of raising it, moves
a four-round task from 75% to 92%. And its value *grows* as chains get longer,
which is unusual among fixes.

**The number of tools is not the problem; tools that look alike are.**
{{eq:max-distractor}} shows that the damage grows only with the logarithm of the
number of tools, but depends sharply on how easy they are to tell apart.
`tool-set-audit` shows a 34-tool system failing because fourteen of its tools
sit in families whose members do the same thing. **No description can make two
identical functions distinguishable.** So the fix is to merge them into one tool
with a parameter.

Two side effects of {{eq:dispatch-loop}} were never designed by anyone. First,
the context grows so that total prefill is $O(I^2m)$ {{eq:tool-loop-cost}} —
roughly the square of the number of rounds — and prefix caching gets most of that
back. Second, tool results enter the context **with no special status**. That is
exactly what opens the door to indirect prompt injection. It is not a coding
mistake. It follows directly from how the loop has to work.

## 21. Further Reading

{{cite:schick2023}} is the one research paper here that answers a question the
engineering does not: *when* is a call worth making? Its self-supervised method
is elegant. It inserts candidate calls into text and keeps the ones that make
the following text easier to predict (lower perplexity). It is the only serious
attack on {{eq:call-decision}}.

{{cite:willard2023}} from the previous chapter is the practical foundation. A
tool call is a schema, so everything in it applies unchanged.

Beyond those, the most useful sources are provider API documentation and the
source code of open agent frameworks. The reason is the same as in
{{ch:llm-prompt-lifecycle}}: this is engineering practice that nobody has written
up carefully, and reading a real dispatch loop teaches you more than reading
about one.

**Where to go next:** {{ch:llm-hallucination}} takes up the semantic failures
that constraints and validation leave behind. That includes the argument
hallucination this chapter found and could not solve.
