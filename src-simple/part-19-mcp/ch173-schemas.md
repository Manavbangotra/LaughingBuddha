---
id: mcp-schemas
number: 173
part: XIX
tier: full
status: draft
requires: [distinctness-not-count, decision-cost-versus-dilution,
           enumerate-before-remove, connectivity-is-the-real-quantity]
provides: [schemas-are-rent, verbosity-is-multiplicative,
           retrieval-trades-context-for-recall, retrieval-crossover-is-small,
           context-is-a-budget, allocation-depends-on-budget]
citations: [mcp2026spec, qin2023toolllm, patil2023gorilla, li2023apibank,
            schick2023toolformer]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Tell apart two different costs of a tool inventory (the full list of tools a
  model can see). One is the cost in *selection*: picking the right tool. The
  other is the cost in *context*: the space the tool list takes up in the
  model's input.
- Explain why {{ch:ag-tool-calling}}'s result — "the number of tools is nearly
  free" — fits with a large inventory being ruinous.
- Compute the *token rent* of a set of schemas: the number of tokens they take
  up on every request.
- Explain why the length of tool descriptions is the most powerful thing a
  server author controls.
- Find the inventory size at which *retrieval* — showing the model only a few
  tools picked by a search — starts to win.
- Split a context budget on purpose, instead of letting it be whatever is left
  over.

## 2. Why This Matters

{{ch:ag-tool-calling}} measured tool selection at $100\%$ with four tools and
$100\%$ with $128$. It concluded that tool *count* is nearly free, while tool
*overlap* is expensive. That result is correct. But it is about the
**decision**: which tool to pick.

This chapter is about the **bill**, and the bill behaves completely differently.
A tool's *schema* is its name, its description and the types of its arguments.
That schema is text in the model's context. You pay for it on every request,
whether or not the tool is called ({{eq:schemas-are-rent}}). Think of it as rent:
you pay it every month whether you use the room or not.

{{sec:9-practical-example}} finds that, going from eight tools to two thousand,
selection loss moves only from $9.0\%$ to $13.5\%$. Over the same range,
dilution loss moves from $3.9\%$ to $99.9\%$. (*Dilution* is the drop in quality
when the context fills with text that crowds out what matters.) In plain words:
with two thousand tools in view, the model can still pick well, but the pile of
descriptions leaves it almost unable to do the task.

**Tool count is nearly free for selection and ruinous for context.** The two
findings do not conflict. But a team that read the first one as permission to
connect every available server will run straight into the second.

One variable in that bill is fully under a server author's control, and it costs
nothing to change: how long the descriptions are. The same $512$ tools cost
$33{,}792$ tokens when described briefly. Written as reference documentation,
they cost $253{,}440$. Task success is $58.0\%$ against $1.4\%$
({{eq:verbosity-is-multiplicative}}). A wordy server charges every host that
connects to it, on every request, forever.

The way out is *retrieval*. You index the inventory, like a search engine
indexes web pages, and show the model only what this request probably needs.
That is the standard answer at {{cite:qin2023toolllm}}'s scale of sixteen
thousand APIs. It turns a context problem into a *recall* problem — the risk
that the search misses the tool you needed
({{eq:retrieval-trades-context-for-recall}}). And the crossover comes earlier
than people expect. Retrieval starts winning somewhere between sixteen and
sixty-four tools ({{eq:retrieval-crossover-is-small}}).

The chapter ends on the budget the schemas compete for. Schemas, preloaded
resources and conversation history all draw on the same context. Each one helps
less and less as it grows, and each one dilutes the others. So how you split the
context is a real decision ({{eq:context-is-a-budget}}). Almost nobody makes it.
The split that happens by default is heavy on history, and it is $20.6$ points
worse than the best.

## 3. Prerequisites

{{ch:ag-tool-calling}}'s {{eq:distinctness-not-count}}. This chapter adds a
condition to it rather than contradicting it. Also its
{{eq:enumerate-before-remove}}, because *enumerated* arguments (arguments with a
listed set of allowed values) cost tokens as well as making calls more reliable.

{{ch:mcp-primitives}}'s {{eq:decision-cost-versus-dilution}}. Its dilution term
is the same one charged here.

{{ch:ag-memory}}'s dilution result, which is the effect underneath all of this.

{{ch:mcp-why}}'s view of MCP as a way to connect things. *Discovery* — finding
out what tools exist — is what makes a large inventory reachable at all.

## 4. Intuitive Explanation

Connect a host to six MCP servers, and look at what reaches the model.

Before the user's message, before any reasoning, the context already holds a
description of every tool from every one of those servers. A filesystem server
brings a dozen tools. An issue tracker brings twenty. A cloud provider's server
can bring hundreds. Each tool has a name, a sentence or two of description, and
a *JSON Schema* — a formal description that names each argument and gives its
type.

That is a lot of text, and it is there on *every single request*. The model pays
for it when it uses a tool, and also when it does not.

Now recall what {{ch:ag-tool-calling}} found: adding tools barely hurt
selection. Making a distinct inventory four times bigger cost nothing you could
measure. It is easy to read that as "connect everything, the model will cope."

The model will cope with *choosing*. It will not cope with the context.
{{ch:ag-memory}} found that making a context window longer made recall of recent
facts *worse*, because everything in the context competes with everything else.
Tool schemas are in the context, so tool schemas compete. They compete with the
user's actual question, with the documents that were retrieved, and with the
conversation so far.

{{sec:9-practical-example}} separates the two effects, and they pull far apart.
Selection gets worse slowly, *logarithmically*: each doubling of tools adds only
a little harm. Dilution gets worse *linearly* in tokens: every extra token adds
the same harm. And there are a lot of tokens.

That brings the design question somewhere unexpected. The most important single
thing a server author does is decide how long the descriptions are. Brief versus
documentation-length is a factor of seven in tokens. And the author writing them
cannot see how many other servers are connected next to theirs.

At scale, the way out is the one every large system reaches: don't show
everything. Index the tools, and for each request fetch the handful most likely
to be relevant. {{cite:qin2023toolllm}} worked with sixteen thousand APIs, and
nobody puts sixteen thousand schemas anywhere. It is like a library: you do not
read every book to find one, you use the catalogue.

Retrieval has a specific cost. It can fail to show the tool the task needed. When
that happens, the tool might as well not exist. So retrieval turns a context
problem into a recall problem, and recall becomes the number to measure.

The surprise is how *early* this pays off. Retrieval starts winning somewhere
between sixteen and sixty-four tools. That is one or two servers, not a whole
marketplace. Hosts that connect a dozen servers with no retrieval layer are past
the crossover. They get worse in a way nobody blames on the tool list, because
the tool list is not what seems to have changed.

Then there is the larger question the schemas belong to. Context is a budget
with three claimants: tool schemas, preloaded resources, and conversation
history. Each helps, with *diminishing returns* — every extra token helps a bit
less than the last. Each dilutes the others. There is a best split, and almost
nobody chooses one. Schemas take whatever the connected servers need. Resources
take whatever someone configured once. And history takes the rest, just by the
conversation continuing.

## 5. Formal Explanation

Take an inventory of $n$ tools. Each has on average $a$ arguments. The
description of each tool costs $d$ tokens, each argument costs $\alpha$ tokens,
and a *verbosity multiplier* $\nu$ scales how wordy everything is. The token rent
is:

$$T(n) = n\,\nu\,(d + \alpha a)$$ (eq:schemas-are-rent)

This is **linear in $n$ and linear in $\nu$**, and you pay it on every request.
Selection, by contrast, gets worse with the *logarithm* of the number of
candidates. The reason: distinct points in a high-dimensional space stay far
apart, so distinct tools stay easy to tell apart even when there are many.

$$p_{\text{sel}}(n) = p_0^{\,1 + \log_2 n / c}$$

Task success over $k$ steps combines both:

$$S(n) = p_{\text{sel}}(n)^{k}\cdot\big(p_r(1 - \delta T(n))\big)^{k}$$

Take the derivative. The selection term adds $O(k\log n)$ to $-\log S$, and the
dilution term adds $O(k\,\delta\,n\nu(d+\alpha a))$. (Here the big O just means
"grows like".) **Linear beats logarithmic.** So for any fixed $\delta > 0$ there
is a size $n$ past which dilution dominates, no matter how good selection is.

Since $\nu$ multiplies the dominant term:

$$\frac{\partial \log S}{\partial \nu} = -k\,\delta\,n(d+\alpha a)\Big/\big(1 - \delta T\big)$$ (eq:verbosity-is-multiplicative)

**Verbosity is as expensive as tool count, and it is free to change.**

Now retrieval. Show $r \ll n$ schemas, chosen by an index with recall
$\varrho$. Recall is the probability that the needed tool is among those shown.
Success becomes:

$$S_{\text{ret}}(n, r) = \varrho(r)\cdot p_{\text{sel}}(r)^{k}\cdot\big(p_r(1-\delta T(r))\big)^{k}$$ (eq:retrieval-trades-context-for-recall)

The dilution term now depends on $r$, not $n$. So it stays bounded however large
the inventory grows. The price is the new leading factor $\varrho(r)$, which is a
property of the index, not of the model.

Notice that $\varrho$ rises as $r$ grows, while the dilution term falls. So there
is a best $r$. A decent index makes $\varrho$ level off quickly, while dilution
keeps growing. So that best value is *small*.

Set $S_{\text{ret}}(n, r^*) = S(n)$ and solve for the crossover:

$$n^* \approx r^* + \frac{-\log \varrho(r^*)}{k\,\delta\,\nu(d+\alpha a)}$$ (eq:retrieval-crossover-is-small)

The second term is the recall penalty divided by the dilution cost per tool. With
realistic values both are small, so **$n^*$ is tens, not thousands.** In plain
words: retrieval pays off once you have a few dozen tools, not a few thousand.

Finally, the budget. Let the total context $B$ be split $B = \sum_i \beta_i B$
among parts $i$. Each part has a benefit that levels off, and all parts share the
dilution:

$$S(\boldsymbol{\beta}) = \prod_i q_i(\beta_i B)^{w_i}\cdot\big(p_r(1-\delta B\textstyle\sum_i \beta_i)\big)^{k}, \qquad q_i(t) = f_i + (1-f_i)\big(1 - e^{-t/s_i}\big)$$ (eq:context-is-a-budget)

Each $\log q_i$ rises and bends downward (concave increasing). The dilution term
falls in a straight line. So $\log S$ is concave over all possible splits, and it
has exactly one best point inside. Two consequences follow:

$$\frac{\partial \beta_i^*}{\partial B} \ne 0$$ (eq:allocation-depends-on-budget)

First, **the best split moves with the budget.** A setup tuned for a small
window is wrong for a large one. Second, the benefit levels off while the cost
does not. So $S$ is *non-monotone* in $B$ itself: it rises and then falls.
**There is a best amount of context, and it is finite.**

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Linear beats logarithmic — eventually, and then suddenly.**
{{ch:ag-tool-calling}}'s result and this one both hold because they grow at
different rates. At small $n$ the log term is visible and the linear term is
tiny. The crossover is not gradual, because a straight line overtaking a
logarithm does so decisively. That is why teams feel tool-list bloat as a cliff,
not a slope. Everything seems fine, and then it is suddenly not.

**The best retrieval width is small, because recall levels off and dilution
does not.** From {{eq:retrieval-trades-context-for-recall}}, $\varrho(r)$ is
concave and approaches one, while $T(r)$ is a straight line. Each extra tool you
show adds less and less recall, at a constant cost. So the best point sits where
a decent index already has most of its recall — usually under a dozen tools.

**Context has a finite best amount.** In {{eq:context-is-a-budget}}, the benefit
terms level off and the cost term does not. So more context is not always
better. This is a stronger claim than "long contexts get worse". It says there is
a point past which adding even *relevant* material makes things worse.
{{sec:9-practical-example}} finds where that point is.

## 7. Internal Mechanics

### 7.1 What a schema actually costs

```mermaid {#fig:schema-rent caption="Every connected server's schemas are present on every request. The rent is paid whether or not any tool is called."}
flowchart TD
    S1[server A: 12 tools] --> CTX[request context]
    S2[server B: 20 tools] --> CTX
    S3[server C: 140 tools] --> CTX
    R[preloaded resources] --> CTX
    H[conversation history] --> CTX
    Q[the user's question] --> CTX
    CTX --> LM[model]
    LM --> ANS[one tool call, or none]
```

The diagram is drawn to show one imbalance. Everything on the left is paid for
every time, and the output uses at most one of them.

Here is a rough count per tool. A dozen tokens for the name and a one-line
description. Then thirty-odd tokens per documented argument, with its type and
rules. A typical tool has four or five arguments. That comes to roughly $170$
tokens per tool. So a hundred-tool inventory is a standing charge of $17{,}000$
tokens — on every request, before the user has typed a word.

### 7.2 The argument-count tension with {{ch:ag-tool-calling}}

{{eq:enumerate-before-remove}} found that listing an argument's valid values
worked better than removing the argument entirely. Constraints buy reliability.

But those lists also cost tokens, and this chapter says tokens are not free. The
two results fit together through scale, not through compromise. An enumeration
on a tool that is *shown* is worth its cost. It prevents a mistake on a tool the
model is actually considering.

So this is an argument for retrieval, not for brevity. **Show fewer tools,
described more completely**, rather than more tools described thinly. The first
keeps {{ch:ag-tool-calling}}'s reliability, and pays {{eq:schemas-are-rent}} only
on what is shown. The second gives up reliability in order to pay rent on tools
that will not be used.

### 7.3 Writing a description that earns its tokens

Given {{eq:verbosity-is-multiplicative}}, the question is what belongs in a
description and what does not.

**Belongs**:

- What makes this tool different from the others in the inventory. That is
  {{eq:distinctness-not-count}}'s variable, and it is the only thing selection
  really needs.
- Argument rules that prevent badly formed calls.
- The one non-obvious precondition, if there is one.

**Does not belong**:

- Prose about what the underlying service is.
- Examples, unless the shape of the call truly cannot be guessed.
- What the errors mean. That belongs in the error message, where
  {{ch:ag-tool-calling}} found it worth far more anyway.
- Anything a reader would call background.

The test: **would removing this sentence make the model more likely to choose
the wrong tool?** If not, it is rent with no return.

### 7.4 Discovery, and what the protocol supplies

{{cite:mcp2026spec}} provides a required `server/discover` RPC (a remote call).
It returns the server's supported versions, its capabilities and its identity,
along with a tool list for each server. What it does not provide — on purpose —
is searching or ranking tools across servers.

That is the host's job. And it is the layer this chapter says most hosts are
missing. The protocol makes the inventory *enumerable*: you can list it. Deciding
which slice to show the model is not the protocol's concern, because that depends
on the request, the conversation, and the host's own budget.

{{cite:patil2023gorilla}} is the relevant earlier result. Pairing generation
with a document retriever did two things. It reduced *API hallucination* —
the model inventing calls that do not exist. And it let the system keep up with
documentation changes without retraining. The same mechanism, applied to
schemas, is what keeps a large inventory usable.

### 7.5 Retrieval failure is invisible

The $\varrho$ term in {{eq:retrieval-trades-context-for-recall}} deserves its own
warning. Its failure looks different from the others in this chapter.

When retrieval misses, the model does not see a missing tool. It sees an
inventory that does not contain what it needs. So it does the sensible thing: it
uses something else, or it says it cannot help. Neither looks like a retrieval
failure. The trace shows a model that chose badly or gave up.

So a host with a retrieval layer needs to measure recall *directly*. Take tasks
where you know the correct tool, and check whether that tool was among those
shown. Nothing else will reveal the problem, and the symptom is easy to blame on
the model instead.

### 7.6 The budget nobody allocates

The three claimants on context come from three different places, and none of
them negotiates with the others.

**Schemas** are set by which servers a user connected. That is a configuration
choice, usually made for what the servers can do, not for what they cost.

**Resources** are set by the host's preloading policy. {{ch:mcp-primitives}}
showed this should depend on how fast content changes and how well the model
selects. In practice it is a fixed list.

**History** grows by itself. It needs no decision at all. That is why the
history-heavy split is the one that shows up on its own in every long session.
{{sec:9-practical-example}} finds it the worst of the four defaults tested.

The fix is to make the split explicit. Name the line items, give each one a cap,
and enforce the caps. You do not need precision, because the results are flat
near the best point: an even three-way split was within $1.8$ points of best.
But the defaults that happen by accident are much further off.

### 7.7 Why bigger windows do not fix this

{{eq:allocation-depends-on-budget}} carries a warning worth spelling out for the
case teams actually meet.

When a host moves to a model with a much larger context window, the natural move
is to relax every cap. {{sec:9-practical-example}} finds that success peaks around
$24{,}000$ tokens and falls to $9.7\%$ at $160{,}000$. The reason: each part's
benefit levels off, while the dilution cost keeps growing.

And the best split *shifts* as the budget grows. At $4{,}000$ tokens, the best
split spends nothing on history. By $24{,}000$, it spends over a quarter on
history. A setup tuned when space was scarce gives too little to history and too
much to schemas. So a team that upgrades the window and changes nothing else
keeps a split chosen for a different situation. Then it concludes the larger
window did not help.

**It did help. It was filled in the wrong proportions.**

### 7.8 The rent is paid by someone who cannot see it

Behind {{eq:schemas-are-rent}} there is a structural problem that no amount of
careful writing fixes. It is worth naming, because it predicts how tool
ecosystems decay.

The server author decides how long the descriptions are. The host pays for them.
And there is no channel between the two. The author cannot see how many other
servers are connected, what the host's context budget is, or how much of it their
tools use. A server can be perfectly reasonable on its own — a hundred and
seventy tokens per tool, forty tools, seven thousand tokens. It stays perfectly
reasonable right up until six such servers are connected together.

This is a *tragedy of the commons* in the exact technical sense. The cost of each
server's wordiness falls on a shared resource, and no one sees the total. It is
like a shared fridge: each person adds just one item, and soon nothing fits. Each
author's sensible local choice to document their tools well adds up to a bad
result for everyone. And nobody involved has done anything wrong.

So the fix cannot be asking server authors to try harder. It has to happen on the
host side, and there are only two ways to do it.

**Retrieval** caps the rent at whatever the host chooses to show, however wordy
the inventory is. That is a second, separate argument for it, on top of
{{eq:retrieval-crossover-is-small}}.

**Truncation** — the host rewriting or trimming descriptions before showing them
— also works. But it throws away exactly the distinguishing details that
{{eq:distinctness-not-count}} says selection depends on.

Retrieval is clearly the better of the two. It reduces the *number* of schemas,
not the *quality* of each one. That is the practical meaning of
{{sec:7-internal-mechanics}}'s earlier rule: show fewer tools, described
completely.

It also suggests what a protocol extension would be for. Suppose a host could
announce its budget, and servers could return schemas at a requested level of
detail. That would close the information gap that causes the commons problem in
the first place. Nothing in {{cite:mcp2026spec}} does this today.

## 8. Implementation

There are two listings. The first prices a tool inventory and finds the
retrieval crossover. The second splits the context budget the schemas compete
for.

```python {tier=A name=schemas-are-rent}
"""What a tool inventory costs before any tool is called.

Every tool a host offers is described in the model's context: a name, a
description, a JSON Schema for its arguments. That description is paid for on
EVERY request, whether or not the tool is used.

ch:ag-tool-calling found selection robust to inventory size and fragile to
inventory overlap, and measured selection at 100% with 128 distinct tools. That
result is about the DECISION. This listing is about the BILL, which behaves
differently: a schema is tokens, tokens are context, and ch:ag-memory found
context dilutes (eq:schemas-are-rent).

cite:qin2023toolllm worked with 16,000+ APIs. Nobody puts 16,000 schemas in a
context window, so something has to choose, and the something is retrieval.
"""
import numpy as np

rng = np.random.default_rng(4201)

M = 40000
TOK_NAME = 12           # tokens for a name and one-line description
TOK_ARG = 34            # tokens per documented argument
ARGS_MEAN = 4.5
CTX = 16000             # tokens the host is willing to spend on tool schemas
BASE = 0.995


def schema_tokens(n_tools, args_mean=ARGS_MEAN, verbose=1.0):
    """Tokens consumed by n_tools of schema. `verbose` scales description length."""
    return n_tools * (TOK_NAME * verbose + TOK_ARG * args_mean * verbose)


def dilution(tokens):
    """ch:ag-memory's effect, as a per-step multiplier on reasoning quality."""
    return BASE * (1.0 - 2.2e-6 * tokens)


def run(n_tools, m=M, steps=5, args_mean=ARGS_MEAN, verbose=1.0,
        retrieved=None, recall=0.94, p_select_base=0.985):
    """`retrieved` is how many tools are actually put in context; None means all.
    Retrieval may miss the needed tool, at rate 1 - recall."""
    shown = n_tools if retrieved is None else min(retrieved, n_tools)
    toks = schema_tokens(shown, args_mean, verbose)
    # Selection degrades gently with how many candidates are visible, per
    # ch:ag-tool-calling: it is overlap that hurts, and overlap grows with count.
    p_sel = p_select_base ** (1.0 + np.log2(max(shown, 1)) / 12.0)
    # Retrieval can simply fail to surface the right tool.
    present = np.ones(m, dtype=bool) if retrieved is None else \
        (rng.random(m) < recall)
    ok_sel = (rng.random((m, steps)) < p_sel).all(1)
    p_reason = dilution(toks)
    ok_reason = rng.random(m) < p_reason ** steps
    ok = present & ok_sel & ok_reason
    return float(ok.mean()), toks, float(p_sel)


print(f"A schema costs about {TOK_NAME} tokens of name and description plus")
print(f"{TOK_ARG} per argument, at {ARGS_MEAN} arguments on average. Every")
print("request pays for every tool offered.")
print()
print(f"{'tools':>8}{'schema tokens':>15}{'select/step':>13}{'success':>10}")
print("-" * 46)
tab = {}
for n in (8, 32, 128, 512, 2048):
    r = run(n)
    tab[n] = r
    print(f"{n:>8}{r[1]:>15,.0f}{r[2]:>13.2%}{r[0]:>10.1%}")

print()
print()
print("Where the loss comes from. 'Selection' is the decision degrading with")
print("candidate count; 'dilution' is the schema text crowding the context.")
print()
print(f"{'tools':>8}{'selection loss':>16}{'dilution loss':>15}{'total':>9}")
print("-" * 48)
sep = {}
for n in (8, 128, 512, 2048):
    toks = schema_tokens(n)
    p_sel = run(n)[2]
    sel = 1 - p_sel ** 5
    dil = 1 - dilution(toks) ** 5
    sep[n] = (sel, dil)
    print(f"{n:>8}{sel:>16.1%}{dil:>15.1%}{1 - tab.get(n, run(n))[0]:>9.1%}")

print()
print()
print("Verbosity is the variable a server author controls directly, and it is")
print("multiplicative in the token cost. 512 tools:")
print()
print(f"{'description length':>20}{'schema tokens':>15}{'success':>10}")
print("-" * 45)
vb = {}
for v, label in ((0.4, "terse"), (1.0, "typical"), (1.8, "generous"),
                 (3.0, "documentation")):
    r = run(512, verbose=v)
    vb[label] = r
    print(f"{label:>20}{r[1]:>15,.0f}{r[0]:>10.1%}")

print()
print()
print("Retrieval: show only the k most relevant schemas. The cost is that")
print("retrieval sometimes fails to surface the tool the task needs.")
print()
print(f"{'shown of 2048':>15}{'schema tokens':>15}{'recall 99%':>12}"
      f"{'recall 94%':>12}{'recall 85%':>12}")
print("-" * 66)
rt = {}
for k in (8, 16, 32, 64, 2048):
    row = tuple(run(2048, retrieved=(None if k == 2048 else k), recall=rc)[0]
                for rc in (0.99, 0.94, 0.85))
    rt[k] = (schema_tokens(min(k, 2048)), row)
    label = "all" if k == 2048 else str(k)
    print(f"{label:>15}{schema_tokens(min(k, 2048)):>15,.0f}"
          + "".join(f"{v:>12.1%}" for v in row))

print()
print()
print("And the inventory size at which retrieval starts winning, which is the")
print("number a host actually needs.")
print()
print(f"{'inventory':>11}{'show all':>11}{'retrieve 24':>14}{'better':>11}")
print("-" * 47)
xo = {}
for n in (16, 64, 256, 1024, 4096):
    a = run(n)[0]
    b = run(n, retrieved=24)[0]
    xo[n] = (a, b)
    print(f"{n:>11}{a:>11.1%}{b:>14.1%}"
          f"{('retrieve' if b > a else 'show all'):>11}")

print(f"""
The first table looks like ch:ag-tool-calling's result reversed, and the second
shows it is not.

Selection loss barely moves: {sep[8][0]:.1%} at {8} tools and {sep[2048][0]:.1%} at
{2048}. That is that chapter's finding intact -- **the DECISION is nearly free in
inventory size**, because distinct tools stay distinguishable.

Dilution loss goes {sep[8][1]:.1%} to {sep[2048][1]:.1%}. That is the bill, and it
is a different quantity entirely (eq:schemas-are-rent). A schema is text in the
context window; it is paid for on every request whether or not the tool is used;
and ch:ag-memory found that everything present competes with everything else.

So the two chapters do not disagree. **Tool count is nearly free for selection and
ruinous for context**, and a team that read the first result as permission to
connect every server available will discover the second.

The verbosity table is the part a server author controls unilaterally. The same
{512} tools cost {vb['terse'][1]:,.0f} tokens described tersely and
{vb['documentation'][1]:,.0f} written as documentation, for
{vb['terse'][0]:.1%} against {vb['documentation'][0]:.1%}.

**Description length is multiplicative in the rent**, and it is the one variable
in this listing that costs nothing to change. A server whose descriptions read
like reference documentation is charging every host that connects to it, on every
request, forever.

The retrieval table is the way out, and it is the standard answer at
cite:qin2023toolllm's scale: index the inventory, show only the schemas this
request plausibly needs. Showing {8} of {2048} gives {rt[8][1][1]:.1%} against
{rt[2048][1][1]:.1%} for showing everything.

Note the direction within that table: showing FEWER is better.
{rt[8][1][1]:.1%} at {8} shown against {rt[64][1][1]:.1%} at {64}, even though a
larger set is more likely to contain the right tool. The marginal recall is worth
less than the marginal dilution, which is the same shape ch:mcp-primitives found
for resources.

Retrieval is not free either -- the recall columns are the cost. At {0.85:.0%}
recall the whole scheme gives {rt[8][1][2]:.1%}, because the tool the task needed
was sometimes not shown. **Retrieval converts a context problem into a recall
problem**, and the recall is now the thing to measure.

The last table gives the number a host actually needs: retrieval starts winning
between {16} and {64} tools. Below that, show everything and do not build an
index. Above it, the index is not an optimisation -- at {1024} tools, showing
everything gives {xo[1024][0]:.1%}.

Which is a much smaller crossover than people expect, and it is why hosts that
connect a dozen servers without a retrieval layer degrade in a way nobody
attributes to the tool list.""")
```

The second listing asks how to divide the context.

```python {tier=A name=context-is-a-budget}
"""Allocating a context budget, which almost nobody does deliberately.

Three things compete for the same context, and each is added by a different part
of the system:

  schemas    tool descriptions, added by whichever servers are connected
  resources  ch:mcp-primitives' preloaded content, added by the host
  history    the conversation so far, added by simply continuing

Each helps, with diminishing returns, and each dilutes the others -- so the total
is capped and the SPLIT is a real decision (eq:context-is-a-budget).

In practice nobody makes it. Schemas take whatever the connected servers happen
to need, resources take what the host was configured to preload, and history
takes the rest. This listing asks what that costs against an allocation chosen on
purpose.
"""
import numpy as np

rng = np.random.default_rng(4241)

M = 30000
STEPS = 6
BUDGET = 24000          # tokens available for schemas + resources + history
BASE = 0.995
DILUTE = 2.0e-6         # per-token degradation of reasoning

# Each component's benefit saturates: the first tokens matter far more than the
# last. `scale` is the token count at which roughly 63% of the benefit is had.
COMPONENTS = {
    "schemas":   dict(scale=3000.0, weight=0.34, floor=0.30),
    "resources": dict(scale=6000.0, weight=0.40, floor=0.35),
    "history":   dict(scale=4000.0, weight=0.26, floor=0.55),
}


def component_quality(name, tokens):
    """Saturating benefit: floor with nothing, approaching 1 with plenty."""
    c = COMPONENTS[name]
    return c["floor"] + (1.0 - c["floor"]) * (1.0 - np.exp(-tokens / c["scale"]))


def run(alloc, m=M, steps=STEPS, budget=BUDGET, dilute=DILUTE):
    """`alloc` maps component -> fraction of budget. Success needs every
    component to do its job, against a reasoning quality that degrades with the
    total tokens present."""
    total = sum(alloc.values()) * budget
    q = 1.0
    for name, frac in alloc.items():
        q *= component_quality(name, frac * budget) ** (
            COMPONENTS[name]["weight"] * 3.0)
    p_step = BASE * (1.0 - dilute * total)
    ok = rng.random(m) < (q * p_step ** steps)
    return float(ok.mean()), total


def sweep_best(budget=BUDGET, grid=11, m=20000):
    """Search the simplex for the best split."""
    best, arg = -1.0, None
    for i in range(grid + 1):
        for j in range(grid + 1 - i):
            k = grid - i - j
            a = {"schemas": i / grid, "resources": j / grid,
                 "history": k / grid}
            v = run(a, m=m, budget=budget)[0]
            if v > best:
                best, arg = v, a
    return arg, best


print(f"{M:,} tasks. {BUDGET:,} tokens to divide between tool schemas,")
print("preloaded resources, and conversation history. Each helps with")
print("diminishing returns; all three dilute.")
print()
print(f"{'allocation':>34}{'schemas':>9}{'resources':>11}{'history':>9}"
      f"{'success':>10}")
print("-" * 73)
PLANS = [
    ("even thirds", {"schemas": 1 / 3, "resources": 1 / 3, "history": 1 / 3}),
    ("schema-heavy (many servers)", {"schemas": 0.6, "resources": 0.25,
                                     "history": 0.15}),
    ("resource-heavy (preload all)", {"schemas": 0.15, "resources": 0.65,
                                      "history": 0.20}),
    ("history-heavy (long chat)", {"schemas": 0.15, "resources": 0.15,
                                   "history": 0.70}),
]
tab = {}
for name, a in PLANS:
    r = run(a)
    tab[name] = r
    print(f"{name:>34}{a['schemas']:>9.0%}{a['resources']:>11.0%}"
          f"{a['history']:>9.0%}{r[0]:>10.1%}")

best_alloc, best_v = sweep_best()
print(f"{'best split found':>34}{best_alloc['schemas']:>9.0%}"
      f"{best_alloc['resources']:>11.0%}{best_alloc['history']:>9.0%}"
      f"{run(best_alloc)[0]:>10.1%}")

print()
print()
print("The cost of allocating by accident. Gap between the best split and each")
print("of the plausible defaults:")
print()
bv = run(best_alloc)[0]
print(f"{'allocation':>34}{'success':>10}{'gap to best':>13}")
print("-" * 57)
for name, _ in PLANS:
    print(f"{name:>34}{tab[name][0]:>10.1%}{tab[name][0] - bv:>+13.1%}")

print()
print()
print("More context is not monotonically better: the dilution term applies")
print("to every token, including the useful ones. Sweeping the total spend,")
print("each row allocated at its own best split:")
print()
print(f"{'tokens spent':>14}{'schemas':>9}{'resources':>11}{'history':>9}"
      f"{'success':>10}")
print("-" * 53)
us = {}
for B in (4000, 12000, 24000, 48000, 96000, 160000):
    a, _ = sweep_best(budget=B)
    v = run(a, budget=B)[0]
    us[B] = (a, v)
    print(f"{B:>14,}{a['schemas']:>9.0%}{a['resources']:>11.0%}"
          f"{a['history']:>9.0%}{v:>10.1%}")
peak = max(us, key=lambda b: us[b][1])

print()
print()
print("The split itself moves with the budget, which is what teams get wrong")
print("when they upgrade to a larger window and change nothing else.")
print()
print(f"{'tokens spent':>14}{'schemas':>9}{'resources':>11}{'history':>9}")
print("-" * 43)
for B in (4000, 12000, 24000, 48000):
    a = us[B][0]
    print(f"{B:>14,}{a['schemas']:>9.0%}{a['resources']:>11.0%}"
          f"{a['history']:>9.0%}")

print(f"""
The first table prices four allocations that all arise by accident, and the
spread between them is the finding.

The best split found is {best_alloc['schemas']:.0%} schemas,
{best_alloc['resources']:.0%} resources, {best_alloc['history']:.0%} history, at
{bv:.1%}. An even three-way split gives {tab['even thirds'][0]:.1%}, which is
respectable -- the surface is flat near its peak. The specific bad defaults are
not respectable: a schema-heavy host that connected many servers loses
{bv - tab['schema-heavy (many servers)'][0]:.1f} points, and a long conversation
that has crowded out everything else loses
{bv - tab['history-heavy (long chat)'][0]:.1f}.

**Nobody chooses these allocations. They are what is left over**
(eq:context-is-a-budget): schemas take what the connected servers need, resources
take what someone configured, and history takes the rest by simply continuing.
The history-heavy row is the one that arrives on its own, in every long session,
without any decision being made.

The second table is the result worth arguing with. Success peaks at
{peak:,} tokens and falls to {us[160000][1]:.1%} at {160000:,}.

**More context is not monotonically better**, because the dilution term applies to
every token including the useful ones. The benefit of each component saturates --
the first few thousand tokens of tool schema carry nearly all of the tool
capability -- while the cost does not saturate at all. Past the peak, additional
context is subtracting.

That is worth stating carefully, because it is easy to over-read. It does not say
large windows are useless; it says filling them is not free, and the filling is
usually automatic. A host that grew its context four times over and put four times
as much in it has moved right along this curve, not up.

The last table is the practical trap. At {4000:,} tokens the best split spends
{us[4000][0]['history']:.0%} on history -- nothing at all -- and at {24000:,} it
spends {us[24000][0]['history']:.0%}.

**The right split depends on the budget**, so a configuration tuned for a small
window is wrong for a large one in a specific direction: it under-weights history
and over-weights schemas. Teams that upgrade to a larger window and change nothing
else keep an allocation that was chosen for scarcity, and then conclude the larger
window did not help.

The general instruction is the one this listing was built to make concrete.
**Allocate the context deliberately, as a budget with named line items**, rather
than letting three subsystems each take what they want. The line items are
knowable, the curve is flat near its peak so precision is not required, and the
defaults that arise by accident are the ones furthest from it.""")
```

## 9. Practical Example

The first listing prices inventories at roughly $170$ tokens per tool:

```
   tools  schema tokens  select/step   success
----------------------------------------------
       8          1,320       98.13%     87.7%
     128         21,120       97.64%     68.2%
     512         84,480       97.39%     30.5%
    2048        337,920       97.14%      0.1%
```

Broken into its two parts:

```
   tools  selection loss  dilution loss    total
------------------------------------------------
       8            9.0%           3.9%    12.3%
     128           11.3%          23.1%    31.8%
    2048           13.5%          99.9%    99.9%
```

**Selection loss barely moves, and dilution loss explodes**
({{eq:schemas-are-rent}}). {{ch:ag-tool-calling}}'s finding still holds: the
*decision* is nearly free in inventory size. But it is a different quantity from
the *bill*.

Verbosity, at $512$ tools:

```
  description length  schema tokens   success
---------------------------------------------
               terse         33,792     58.0%
             typical         84,480     30.8%
       documentation        253,440      1.4%
```

**Description length multiplies the rent** ({{eq:verbosity-is-multiplicative}}).
And it is the one variable here that costs nothing to change. A server whose
descriptions read like reference documentation charges every host that connects
to it, on every request.

Retrieval over a $2{,}048$-tool inventory:

```
  shown of 2048  schema tokens  recall 99%  recall 94%  recall 85%
------------------------------------------------------------------
              8          1,320       86.8%       82.3%       73.8%
             32          5,280       82.0%       77.7%       70.3%
             64         10,560       76.8%       73.0%       65.9%
            all        337,920        0.1%        0.1%        0.1%
```

Notice that showing *fewer* tools is better: $86.8\%$ at eight against $76.8\%$
at sixty-four. The extra recall from showing more is worth less than the extra
dilution it brings. And the recall columns are the price you pay. **Retrieval
turns a context problem into a recall problem**
({{eq:retrieval-trades-context-for-recall}}), so recall becomes the thing to
measure.

The crossover:

```
  inventory   show all   retrieve 24     better
-----------------------------------------------
         16      85.6%         80.4%   show all
         64      77.5%         79.1%   retrieve
       1024       8.3%         79.1%   retrieve
```

**Retrieval starts winning between sixteen and sixty-four tools**
({{eq:retrieval-crossover-is-small}}). That is one or two servers, not a
marketplace.

The second listing divides $24{,}000$ tokens three ways:

```
                        allocation  schemas  resources  history   success
-------------------------------------------------------------------------
                       even thirds      33%        33%      33%     52.4%
       schema-heavy (many servers)      60%        25%      15%     44.4%
      resource-heavy (preload all)      15%        65%      20%     47.8%
         history-heavy (long chat)      15%        15%      70%     33.6%
                  best split found      27%        45%      27%     53.6%
```

An even split is within $1.8$ points of the best — the results are flat near the
peak. The *particular* accidental defaults are not. Schema-heavy loses $9.8$
points and history-heavy loses $20.6$. **The history-heavy split is the one that
happens on its own**, in every long session, with no decision made
({{eq:context-is-a-budget}}).

Now sweep the total amount of context, with each row at its own best split:

```
  tokens spent  schemas  resources  history   success
-----------------------------------------------------
         4,000      45%        55%       0%     17.2%
        24,000      27%        45%      27%     53.6%
        96,000      27%        45%      27%     27.6%
       160,000      27%        45%      27%      9.7%
```

**More context is not always better.** Each part's benefit levels off, and the
dilution cost does not. So past the peak, extra context makes things worse.

And the split moves with the budget:

```
  tokens spent  schemas  resources  history
-------------------------------------------
         4,000      45%        55%       0%
        12,000      36%        45%      18%
        24,000      27%        45%      27%
```

At $4{,}000$ tokens the best split spends *nothing* on history. By $24{,}000$ it
spends over a quarter ({{eq:allocation-depends-on-budget}}). A setup tuned when
space was scarce is wrong for a large window, and wrong in a predictable
direction.

## 10. Production Considerations

Count your schema tokens. Every host can work this number out in a minute, and
almost none reports it. It is the standing charge on every request.

Write descriptions to tell tools apart, not to explain them. The test is whether
removing a sentence would make a wrong choice more likely.

Build retrieval once you pass roughly thirty tools. The crossover comes much
earlier than intuition suggests. Above it, the index is not an optional
improvement.

Show few tools, described completely, rather than many described thinly. This
keeps {{ch:ag-tool-calling}}'s reliability and pays rent only on what is shown.

Measure retrieval recall directly, on tasks where you know the correct tool. Its
failure looks like a model failure, and nothing else reveals it.

Name your context line items and cap each one: schemas, resources, history.
Enforce the caps, instead of letting each part take what it wants.

Re-tune the split when the window size changes. The split that was right when
space was scarce gives too little to history.

And do not fill a larger window just because it is there.

## 11. Common Mistakes

**Reading "tool count is free" as true in all cases.** It is free for selection
and expensive for context.

**Writing tool descriptions as documentation.** A factor of seven in rent, paid
by everyone, forever.

**Connecting every available server.** You pass the crossover well before it
feels like it.

**Putting off retrieval until the inventory is large.** It starts paying at tens
of tools.

**Showing more tools to improve recall.** The extra recall loses to the extra
dilution.

**Not measuring retrieval recall.** Its failures get blamed on the model.

**Letting history take whatever is left.** It is the worst default, and the one
that needs no decision.

**Relaxing every cap on a larger window.** Success rises and then falls as
context grows.

## 12. Failure Modes

*Standing-charge decline.* Every request is slightly worse because of tools none
of them used. Nothing in the trace points at the tool list.

*Retrieval miss read as model failure.* The needed tool was never shown. The
trace just shows a poor choice.

*History crowd-out.* A long session slowly loses access to its own tools and
resources, one turn at a time.

*Disappointment after an upgrade.* A larger window is filled in the old
proportions, and judged not to have helped.

*Wordy-server spread.* One server's documentation-length descriptions make every
host that connects it worse. The server's author never sees it.

## 13. Alternatives

**Fewer servers.** The simplest response, and right more often than people try
it.

**Grouping tools behind a dispatcher.** One tool with a "mode" argument instead
of twenty tools. This cuts rent, but risks {{eq:distinctness-not-count}}'s
overlap problem. So you must measure it, not assume it works.

**Progressive disclosure.** Show a compact list, and let the model ask for the
full schemas of the likely candidates. It is a two-step version of retrieval
with a cheap first step.

**Fine-tuning on the inventory.** Train the model on the tool list itself.
{{cite:patil2023gorilla}} found this goes out of date where retrieval does not.
So it cuts rent at the cost of freshness.

**Per-task tool sets.** If the host knows the type of task, it can show a
hand-picked set. This is a *router* over inventories, and it carries
{{ch:as-graph}}'s caveat about rare cases (the "tail") that fixed routes miss.

## 14. Evaluation

Report schema tokens as a main metric, next to latency and cost.

Measure the effect of each connected server on its own: success with and without
it, on tasks that do not use it. That directly measures its rent.

Measure retrieval recall on tasks with known correct tools. Report it separately
from task success.

Sweep the retrieval width instead of picking one value. The best value is small
and the curve is lopsided.

Report the context split — what share went to schemas, resources and history —
for each request. Almost nobody logs this, and it feeds every decision here.

And test at your real window size, since {{eq:allocation-depends-on-budget}} says
the answer moves.

## 15. Advanced Concepts

**Learned retrieval width.** Choose $r$ for each request based on how specific
the query is, instead of fixing it. The structure of
{{eq:retrieval-trades-context-for-recall}} supports this, and nothing implements
it. {{maturity:EMERGING}}.

**Schema compression.** Share type definitions across a server's tools, or send
a compact form that is expanded only for likely candidates. Both attack the
constant in {{eq:schemas-are-rent}} directly.

**Budget negotiation in the protocol.** A host could announce a token budget,
and servers could return schemas at a suitable level of detail. Nothing in
{{cite:mcp2026spec}} supports this, and it would be a natural extension.

**Measuring $\delta$ for each model.** The dilution coefficient is the number
every result here scales with. It differs from model to model and is rarely
published. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-tool-calling}}'s {{eq:distinctness-not-count}} gets a condition added,
not overturned. Count is free for the decision but not for the context, and the
two statements grow at different rates.

{{ch:ag-memory}}'s dilution is the mechanism behind every result here. This is
the chapter where its coefficient really carries weight.

{{ch:mcp-primitives}}'s trade between decisions and dilution is the same curve,
seen from the resource side. This chapter adds the third claimant and turns it
into a budget.

{{cite:patil2023gorilla}}'s result on retrieval over documentation was cited in
{{ch:mcp-why}} as the argument for discovery at runtime. It is the mechanism that
lets a large inventory survive.

Coming next: {{ch:mcp-security}} looks at what else those schemas carry. A
description is text that reaches the model, and {{cite:huang2026mcpthreat}}
found that channel to be the leading client-side weakness.

## 17. Exercises

1. Compute the schema token count for your own connected servers. Where does it
   put you in the first table?

2. Rewrite one server's tool descriptions to the "distinguish only" standard.
   Measure how many tokens you saved.

3. Given a recall curve, derive the best retrieval width from
   {{eq:retrieval-trades-context-for-recall}}. Check it against the listing.

4. Build progressive disclosure — a compact list, then a full schema on request.
   Work out what the extra step costs.

5. Estimate $\delta$ for a model you use. Measure task success while injecting
   irrelevant context.

6. Add a fourth claimant, the system prompt, to the second listing. How much
   does it push out?

## 18. Interview Questions

1. {{ch:ag-tool-calling}} says tool count is nearly free. Why is a
   two-thousand-tool inventory unusable?

2. What is the most powerful thing a server author controls?

3. At what inventory size would you build tool retrieval?

4. Would you show eight tools or sixty-four? Why?

5. Your retrieval layer has $85\%$ recall. What does that look like in a trace?

6. You moved to a window eight times larger, and quality fell. What happened?

## 19. Research Questions

1. Can retrieval width be chosen for each request from how specific the query
   is?

2. What is the right compact form for sending schemas, and what does expanding
   them cost?

3. Should the protocol carry the host's token budget, and would servers respect
   it?

4. How does the dilution coefficient vary across current models, and is it
   published anywhere?

5. Does grouping tools behind a dispatcher trade rent for overlap at a good rate,
   or a bad one?

## 20. Chapter Summary

A tool's schema is text in the context. You pay for it on every request, whether
the tool is used or not ({{eq:schemas-are-rent}}). From eight to two thousand
tools, selection loss moved $9.0\% \to 13.5\%$ and dilution loss moved
$3.9\% \to 99.9\%$. **Tool count is nearly free for selection and ruinous for
context.** {{ch:ag-tool-calling}}'s finding still holds; this is a different
quantity.

Wordiness multiplies that rent. $512$ tools cost $33{,}792$ tokens when brief and
$253{,}440$ as documentation, for $58.0\%$ success against $1.4\%$
({{eq:verbosity-is-multiplicative}}). It is the one variable a server author
controls alone, and it costs nothing to change.

Retrieval is the way out. It turns a context problem into a recall problem
({{eq:retrieval-trades-context-for-recall}}). Showing eight of two thousand tools
gave $82.3\%$, against $0.1\%$ for showing all of them. And showing *fewer* beat
showing more, because extra recall loses to extra dilution. **The crossover is
between sixteen and sixty-four tools** ({{eq:retrieval-crossover-is-small}}) —
one or two servers, not a marketplace.

Schemas compete with preloaded resources and conversation history for one
budget. All of them level off, and all of them dilute
({{eq:context-is-a-budget}}). An even split was within $1.8$ points of the best,
but the accidental defaults were not. Schema-heavy lost $9.8$ points, and
**history-heavy — the split that happens on its own — lost $20.6$.**

And two warnings about size. Success peaked near $24{,}000$ tokens and fell to
$9.7\%$ at $160{,}000$. **More context is not always better**, because benefits
level off and dilution does not. The best split also moves with the budget
({{eq:allocation-depends-on-budget}}): at $4{,}000$ tokens the best split spends
nothing on history. So a setup tuned when space was scarce is wrong for a large
window. A team that upgrades and changes nothing else will conclude the window
did not help.

## 21. Further Reading

{{cite:qin2023toolllm}} and {{cite:li2023apibank}} for inventories at the scale
that makes retrieval unavoidable. {{cite:patil2023gorilla}} for the result on
retrieval over documentation, which this chapter's way out depends on.

{{cite:schick2023toolformer}} for the tool-selection skill that
{{eq:distinctness-not-count}} measures and this chapter charges rent on.

{{cite:mcp2026spec}} for `server/discover`, and for what the protocol leaves to
the host on purpose. That is exactly the retrieval layer
{{sec:7-internal-mechanics}} argues most hosts are missing.

{{ch:ag-tool-calling}} and {{ch:ag-memory}} for the two results this chapter sits
between, and {{ch:mcp-primitives}} for the other claimant on the same budget.
