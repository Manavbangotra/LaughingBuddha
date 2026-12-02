---
id: ag-memory
number: 158
part: XVII
tier: full
status: draft
requires: [checkpoints-cap-the-exponent, thought-buys-composition,
           control-location]
provides: [three-memories, memory-turns-over, curation-scales-with-size,
           staleness-is-invisible, dilution-penalty, scratchpad-removes-an-exponent]
citations: [shinn2023reflexion, yao2023react, liu2024agentbench,
            zhou2024webarena, greshake2023indirect, huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Name the three different mechanisms that people call "memory". For each one, say which
  failure it fixes.
- Explain why making the *context window* longer can make recall *worse*. The context window is
  the amount of past text the model can see at once.
- Work out what a *scratchpad* buys you, depending on how often a derived value is reused. A
  scratchpad is a place where the agent writes down results on purpose.
- Explain why the value of tidying up (*curating*) a memory store grows with the size of the
  store. You will also see why the harm of *not* curating it stays hidden when you only look at
  accuracy.
- Choose a way to rank retrieved memories that still fails safely when you have no signal of how
  fresh an entry is.

## 2. Why This Matters

"Add memory" sounds like one decision. In fact, the phrase covers at least three mechanisms, and
they solve different problems. If you treat it as one decision, a team will simply reach for
whichever mechanism it already has. {{sec:9-practical-example}} measures a clean diagonal, which
you can think of as "each problem has exactly one fix":

- A step that depends on a recent fact is helped by the context, and by nothing else.
- A value that has to be rebuilt from several facts goes from $2.7\%$ to $81.2\%$ with a
  scratchpad. A memory store adds nothing.
- A fact from a previous run is answered $0\%$ of the time without a store and $81.1\%$ of the
  time with one.

**Three needs, three mechanisms, one match each.** In plain words: each tool fixes one kind of
problem, and using the wrong tool barely helps.

The sharpest single result in the chapter is one row in the second table. The researchers made
the context window longer, from six steps to fourteen. Recall of *recent* facts dropped from
$21.0\%$ to $10.5\%$. So the change was not neutral. It made things worse. Recall gets weaker as
the window fills up. It gets weaker for everything in the window, including facts the model was
recalling perfectly well before. **A longer context is not a superset of a shorter one.** (A
superset means "everything the smaller one had, plus more".) That row explains something many
teams have seen in production. They switch to a model with a longer context, and some behaviours
get worse.

The second listing was written to show that memory "turns over" — that piling up entries
eventually does more harm than good. It does not show that. With no curation at all, accuracy
rose steadily, from $56.0\%$ with zero entries to $67.8\%$ with three thousand. What the
measurement *does* support is different, and more useful. At fifty entries, the curation
policies differed by $2.3$ points. At three thousand entries, they differed by $24.2$ points.
**The value of curation grows with size.** So a policy that was rightly judged unnecessary when
the store was small becomes the biggest lever once the store is large.

There is also a failure hiding under that rising accuracy. By three thousand entries, $34.1\%$ of
queries were answered from an entry that was true when it was written but is not true now. That
is about one query in three. The agent has no signal that this is happening. It is not saying
"I do not know". It is answering confidently from something that matched the question. You
cannot see this share in the accuracy column, because that column is going up.

## 3. Prerequisites

You need {{ch:ag-react}}'s observation that a thought stays in the context. Because it stays, a
hard step later on can become an easy one: the agent just reads what it already worked out. This
chapter puts a number on that effect.

From {{ch:ag-planning}}, you need the idea of a *checkpoint*. A plan's verified state — what you
have confirmed is done — is exactly the kind of thing that belongs in a scratchpad. The two are
the same idea at different sizes.

From {{part:7}}, you need attention over a growing context. Attention is how the model decides
which parts of its input to focus on, and it is the mechanism behind the dilution penalty in this
chapter. From {{part:12}}, you need retrieval, meaning looking up relevant documents. The store
in this chapter *is* a retrieval system, and everything from that part applies. This chapter
adds one extra caveat about stale entries.

You also need {{ch:rsn-self-consistency}}'s result about correlation. The short version: a
model tends to trust its own outputs. A memory the agent wrote itself is a source the agent will
trust.

## 4. Intuitive Explanation

Three different things get called memory. Most of the work is just separating them.

**The context** is the raw history of this run. It holds every action taken and every
observation received, carried forward word for word. You do not build it. It is what the agent
loop already does. Its strength is that everything in it is available without any lookup step.
Its limit is that the model pays attention to it imperfectly, and more imperfectly as it fills.

**The scratchpad** is what the agent writes down on purpose: a derived value, a conclusion, a
note about what failed. Here is the difference from the context. The context holds the *inputs*
to a calculation. The scratchpad holds its *result*. That difference is small to describe and
huge in effect.

**The store** is what survives between runs, and it is fetched when it is relevant. It is the
only one of the three that reaches outside the current run. It is also the only one that is a
database problem rather than a prompting problem.

Now the needs. They map onto the three mechanisms one to one.

If a step needs a fact from three steps ago, the context already has it. Adding a scratchpad or a
store changes nothing, because the fact is already there.

Suppose a step needs a value that has to be *combined* from several earlier facts. For example:
the account from step two, the amount from the first message, and the currency implied by step
four. The context has all the ingredients but not the answer. The model redoes the combination
every time it needs it, and the combining is the unreliable part. If you write the result down
once, every later use becomes a simple lookup. It is like doing a long sum once and writing the
total on a sticky note, instead of re-adding the column every time someone asks.

If a step needs something learned in a previous run, nothing in this run contains it. No amount
of context can reach it.

So the three mechanisms are not a ladder where more is always better. They are three answers to
three questions. If you use the wrong one, you lose most of the benefit.

The surprising part concerns the context. It is worth stating carefully, because the industry
has spent several years making context windows longer.

You would expect a longer window to be strictly better: everything the short window held, plus
more. It is not. Recalling something from a context is not like reading a slot from an array.
The model has to *find* the relevant part, and adding irrelevant material makes finding harder.
That is true for the new material, and also for the old. {{sec:9-practical-example}} measures
recall of recent facts getting worse when the window is extended. So a longer window is a
different search problem, not just a bigger box. Think of a desk: a bigger desk holds more
papers, but if you pile more papers on it, the one you need gets harder to find.

That changes what you should do. If a fact matters, do not rely on it sitting somewhere in the
window. Move it somewhere *addressable* — a place where you can find it by name. A scratchpad
and a store are both exactly that. That is why they beat window extension in every row of the
measurement.

The last idea is about what happens to a store over time. Facts go stale, meaning they stop
being true. An entry that was true when it was written still gets retrieved because it *matches*
the question, and matching is not the same as being fresh. The agent gets a confident answer
from a source that looks authoritative but happens to be out of date.

Your instinct may be to delete old entries aggressively. The measurement says otherwise. A
bigger store keeps doing better, because the benefit of having the right entry outweighs the
harm of sometimes bringing up an old one. What changes with size is not whether the store helps
or hurts. What changes is the *value of curation*. And something else grows too: the amount of
quietly wrong output, which does not show up in an accuracy number that is going up.

## 5. Formal Explanation

Split the facts a step can depend on by where they live:

$$\text{dep} \in \{\underbrace{\text{recent}}_{\text{context}},\ \underbrace{\text{derived}}_{\text{scratchpad}},\ \underbrace{\text{distant}}_{\text{context or store}},\ \underbrace{\text{prior}}_{\text{store only}}\}$$ (eq:three-memories)

Each mechanism serves one subset, and the subsets barely overlap. That is the formal meaning of
"they are not substitutes". It is also what {{sec:9-practical-example}}'s diagonal measures.

For the context, here is a model of how well the agent recalls an item at distance $d$ in a
window of size $c$:

$$\Pr[\text{recall}] = \mathbb{1}[d \le c] \cdot \big(p_\ell - \lambda \min(t, c)\big)$$ (eq:dilution-penalty)

Here $t$ is how full the window is, and $\lambda$ is the *dilution rate* per entry — how much
each extra entry weakens recall. The indicator part (the term that is 1 if the item fits in the
window and 0 if not) gets better as $c$ grows. The part in brackets gets *worse* as $c$
grows. So $\partial \Pr / \partial c$ has two terms with opposite signs. For items that
were already inside the window, only the negative one applies:

$$\frac{\partial}{\partial c}\Pr[\text{recall} \mid d \le c] = -\lambda < 0$$ (eq:longer-window-hurts-recent)

**Extending the window always weakens recall of everything already in it.** The extension pays
off only for items that it newly lets in. Whether the overall effect is positive depends on
$\lambda$ compared with the share of dependencies at the new, longer distances. In plain words:
a bigger window helps only if enough of what you need was previously just out of reach.

For the scratchpad, suppose a derived value needs $m$ facts combined. Each combination succeeds
with probability $p_c$. The value is needed $r$ times in a run:

$$S_{\text{recompute}} = \big(p_c^{\,m-1}\big)^{r}, \qquad S_{\text{written}} = p_\ell^{\,r}$$ (eq:scratchpad-removes-an-exponent)

Both expressions are geometric in $r$, meaning the reuse count sits in the exponent. The ratio
between them is $\left(p_\ell / p_c^{m-1}\right)^{r}$. So the scratchpad's advantage grows
geometrically with how often the value is reused. **Writing a derived value down takes a
combination out of the exponent.** This is {{ch:ag-react}}'s "thought as memory" observation,
now with the arithmetic attached. As an analogy: if you have to redo a shaky calculation each
time, the chance of getting all of them right shrinks fast. If you write it down once, each
later use is just reading a note.

For the store, think of retrieval as ranking. Each entry gets a score
$s_i = \mathbb{1}[\text{topic match}] + \varepsilon_i$ — 1 if it matches the topic, plus some
random noise. The top $k$ entries go into the context, and the agent uses the highest-scoring
match. Suppose there are $n$ entries, and a fraction $\sigma$ of them are stale. There are three
possible outcomes:

$$\Pr[\text{no match}] \downarrow n, \qquad \Pr[\text{fresh on top}] \uparrow n, \qquad \Pr[\text{stale on top}] \uparrow n$$ (eq:memory-turns-over)

All three move as $n$ grows. The first one falling is what makes the overall effect positive:
with more entries, "no match" becomes rare. The third one rising is what makes the harm
invisible. It is not a drop in accuracy. It is a growing share of answers that *look correct*
but come from stale entries.

Curation enters as an extra term in the ranking, not as a rule for deleting entries. You can add
$-\gamma \cdot \text{age}$ or $-\gamma \cdot \mathbb{1}[\text{stale}]$ to the score. That means
"push old or stale entries down the list". This shifts probability from the third outcome to the
second. Its value grows with the number of competing entries:

$$\Delta_{\text{curation}}(n) \propto \Pr[\text{stale on top} \mid n] \;\uparrow n$$ (eq:curation-scales-with-size)

That is why the measured gap between policies goes from $2.3$ points at fifty entries to
$24.2$ at three thousand.

## 6. Mathematical Foundation

Three consequences follow.

**The decision to extend the window has a threshold you can compute.** From
{{eq:dilution-penalty}}, extending from $c$ to $c'$ helps if and only if one thing outweighs
another. The thing that must be bigger: the share of dependencies at distances in $(c, c']$,
the newly reachable range. The thing it must beat: the dilution loss $\lambda(c' - c)$, applied to
everything already inside. Both are numbers you can measure. The first is a histogram of how far
back your dependencies reach. The second is a "needle in a haystack" recall curve for your model:
hide a fact, then ask for it. Almost nobody computes this before doubling a window.

**The scratchpad breaks even at one reuse.** From {{eq:scratchpad-removes-an-exponent}}, writing
the value down wins whenever $p_\ell > p_c^{m-1}$. That holds for any $m \ge 2$ at realistic
reliabilities, and it does not depend on $r$ at all. $r$ sets the *size* of the win, not whether
there is one. {{sec:9-practical-example}} measures $+21.1$ points at one reuse and $+77.9$ at
fourteen. **There is basically no case where recomputing a derived value beats recording it.**
That makes this the cheapest clear win in {{part:17}}.

**Staleness, not size, is what should trigger curation.** From
{{eq:curation-scales-with-size}}, the gap between policies is proportional to the chance that a
stale entry ends up on top. That chance is a product of two things: the stale fraction, and the
number of competing entries. Teams see the second (the store is getting big) and act on it. But
the first is what really drives the problem. {{sec:9-practical-example}}'s staleness sweep keeps
size fixed. With no curation, accuracy falls from $86.1\%$ to $46.8\%$ as the stale share goes
$0 \to 75\%$. With a freshness check, it only falls $86.9\% \to 74.1\%$.

The model leaves out one thing on purpose, and it matters for {{sec:12-failure-modes}}. Here,
entries go stale only because time passes. In a real agent, entries also go stale because the
agent *wrote something wrong* — a failed inference recorded as a fact. You cannot tell those
entries apart from correct ones by their age, or by any freshness check based on time. They also
inherit {{ch:rsn-self-consistency}}'s correlation problem: the agent trusts them because it wrote
them.

## 7. Internal Mechanics

### 7.1 The three mechanisms, side by side

```mermaid {#fig:three-memories caption="What each mechanism holds and when it is read. The context is written by the loop; the scratchpad by the agent; the store by a previous run."}
flowchart LR
    A[step] --> B[context: raw history]
    A --> C[scratchpad: derived results]
    D[(store: prior runs)] --> A
    B -. attended, diluted .-> A
    C -. looked up .-> A
    A --> C
    A --> D
```

The arrows into the step are the read paths, and each has a different reliability. The first is
attention over a window that gets diluted as it fills. The second is a lookup of something
written down explicitly. The third is a ranked search over a large set of candidates.

### 7.2 Why a scratchpad entry is not a context entry

Both are just text in the prompt, so the difference can look cosmetic. It is not. The difference
is *addressability* — whether you can find the item by its name and place. A context entry is
one item among many, all competing for the model's attention. A scratchpad entry is written in a
known place with a known name. Retrieving it is closer to a lookup than to a search. Compare
finding a phone number in your contacts with finding it somewhere in last month's chat history.

That is why {{eq:scratchpad-removes-an-exponent}} uses $p_\ell$ (the lookup success rate) rather
than the diluted recall of {{eq:dilution-penalty}}. Give the scratchpad structure — a named
section, a stable key for each fact — and the advantage holds. Let it turn into free-form prose
in the history, and it decays back into ordinary context.

### 7.3 What belongs in a scratchpad

Three kinds of thing, from the biggest payoff to the smallest.

**Derived values**, as in {{eq:scratchpad-removes-an-exponent}}. This means anything the agent
computed from several inputs and will need again.

**Verified state**, which is {{ch:ag-planning}}'s checkpoint. A note like "Segment two
completed; the record exists with id 4471" does two jobs. It is a restore point, and it is a fact
later steps can read without working it out again. The checkpoint and the scratchpad are the
same idea at different sizes, so they should use the same format.

**Failed approaches.** This is {{cite:shinn2023reflexion}}'s episodic memory, and a more general
form of {{ch:ag-loop}}'s deduplication (not repeating the same action). A record of what was
tried changes the context after a failure. That is exactly what
{{eq:context-change-breaks-loops}} requires to break a loop: if the context after a failure is
the same as before, the agent will just try the same thing again.

### 7.4 The store is a retrieval system with one extra problem

Everything in {{part:12}} applies here: chunking (splitting text into pieces), embedding (turning
text into vectors of numbers that can be compared), hybrid search, and reranking. The extra
problem is that the agent wrote each entry at a particular point in time. And
{{eq:memory-turns-over}} says that the share of answers drawn from stale entries grows with the
store.

There are two design responses. First, attach a *validity* signal when you write the entry: a
timestamp, a source, or an expiry date where one is knowable. Use that signal in ranking, not as
a reason to delete, because {{sec:9-practical-example}} shows that deletion is the wrong
instinct. Second, where no validity signal exists, rank by recency (newest first). That recovered
a useful part of the benefit at no cost.

### 7.5 Memory as an attack surface

{{cite:greshake2023indirect}}'s *indirect injection* has a specific consequence here. Indirect
injection means an attacker hides instructions or false facts in content the agent reads. If an
agent writes to its store based on content it read, an attacker can put things into that store.
A store is persistent, shared across runs, and trusted because it is "our own memory". That makes
it a very attractive target.

So writing to memory should be a privileged operation — one that needs special care. Content
that came from untrusted input should be marked as such, and it should not be retrievable as a
fact. That is {{ch:ag-security}}'s subject. It is also one of the few places where the right fix
is a change to the data schema rather than a policy.

## 8. Implementation

There are two listings. The first measures what happens to a store as it grows, and what
curation is worth at each size. The second gives an agent three different needs and tries each
mechanism in turn.

```python {tier=A name=memory-turns-over}
"""More memory is not better memory.

cite:shinn2023reflexion keeps reflective text in episodic memory so later attempts
can read what went wrong. It works, and it is the technique that made agent memory
a standard component. The question this listing asks is what happens when that
memory keeps growing, which is what happens to every deployed system
(eq:memory-turns-over).

The mechanism to watch is not capacity. It is RANKING. An agent retrieves the
entries that look most relevant, and as memory grows the number of entries
competing for those slots grows with it. Some of those entries are stale -- facts
that were true when written and are not now. A stale entry that outranks a fresh
one does not merely fail to help; it supplies a confident wrong answer.

So the interesting variable is the probability that the top-ranked matching entry
is the stale one, and that rises with memory size.
"""
import numpy as np

rng = np.random.default_rng(2141)

N = 40000
TOPICS = 200
K_RETRIEVE = 5            # entries pulled into context per query
RANK_NOISE = 0.45         # how imprecisely relevance is judged
P_USE_FRESH = 0.95        # answers correctly from a fresh matching entry
P_MISLED = 0.80           # follows a stale matching entry into a wrong answer
P_BASE = 0.55             # answers from parametric knowledge, no memory hit
STALE_RATE = 0.35         # share of accumulated entries that have gone stale


def run(n_entries, policy="none", stale_rate=STALE_RATE, k=K_RETRIEVE):
    """Memory holds n_entries. Each has a topic and may be stale. A query on
    topic t retrieves the k highest-scoring entries; score is a topic match plus
    ranking noise. The agent uses the highest-scoring matching entry it sees."""
    if n_entries == 0:
        return float(np.mean(rng.random(N) < P_BASE)), 0.0

    ent_topic = rng.integers(0, TOPICS, size=n_entries)
    ent_age = rng.random(n_entries)                     # 0 newest, 1 oldest
    ent_stale = rng.random(n_entries) < stale_rate * ent_age * 2
    ent_stale &= rng.random(n_entries) < 1.0

    q_topic = rng.integers(0, TOPICS, size=N)
    correct = np.zeros(N, dtype=bool)
    for i in range(N):
        base = (ent_topic == q_topic[i]).astype(float)
        score = base + RANK_NOISE * rng.normal(size=n_entries)
        if policy == "recency":
            score -= 0.5 * ent_age                      # prefer newer entries
        elif policy == "verified":
            score -= 1.5 * ent_stale                    # a freshness check
        top = np.argpartition(-score, min(k, n_entries) - 1)[:k]
        match = top[base[top] > 0]
        if len(match) == 0:
            correct[i] = rng.random() < P_BASE
        else:
            best = match[np.argmax(score[match])]
            if ent_stale[best]:
                correct[i] = rng.random() > P_MISLED
            else:
                correct[i] = rng.random() < P_USE_FRESH
    return float(correct.mean()), float(n_entries)


SIZES = [0, 50, 200, 800, 3000]
N = 4000        # per-query loop is slow; smaller sample, still tight enough

print(f"{TOPICS} topics, {K_RETRIEVE} entries retrieved per query, ranking noise")
print(f"{RANK_NOISE}. An entry that has gone stale misleads the agent")
print(f"{P_MISLED:.0%} of the time; with no matching entry the agent answers")
print(f"from parametric knowledge at {P_BASE:.0%}.")
print()
print(f"{'entries':>9}{'no eviction':>14}{'prefer recent':>16}"
      f"{'freshness check':>18}")
print("-" * 57)
tab = {}
for m in SIZES:
    a = run(m)[0]
    b = run(m, "recency")[0]
    c = run(m, "verified")[0]
    tab[m] = (a, b, c)
    print(f"{m:>9}{a:>14.1%}{b:>16.1%}{c:>18.1%}")

print()
print()
print("Where does the loss come from? Split the outcome by what the retrieval")
print("put in front of the agent, with no eviction.")
print()
print(f"{'entries':>9}{'no match':>11}{'fresh match':>14}{'stale on top':>15}")
print("-" * 49)
split = {}
for m in (50, 200, 800, 3000):
    ent_topic = rng.integers(0, TOPICS, size=m)
    ent_age = rng.random(m)
    ent_stale = rng.random(m) < STALE_RATE * ent_age * 2
    q_topic = rng.integers(0, TOPICS, size=N)
    none_c = fresh_c = stale_c = 0
    for i in range(N):
        base = (ent_topic == q_topic[i]).astype(float)
        score = base + RANK_NOISE * rng.normal(size=m)
        top = np.argpartition(-score, min(K_RETRIEVE, m) - 1)[:K_RETRIEVE]
        match = top[base[top] > 0]
        if len(match) == 0:
            none_c += 1
        elif ent_stale[match[np.argmax(score[match])]]:
            stale_c += 1
        else:
            fresh_c += 1
    split[m] = (none_c / N, fresh_c / N, stale_c / N)
    print(f"{m:>9}{split[m][0]:>11.1%}{split[m][1]:>14.1%}"
          f"{split[m][2]:>15.1%}")

print()
print()
print("How much staleness can memory tolerate? Sweep it at a fixed 800 entries.")
print()
print(f"{'stale share':>13}{'no eviction':>14}{'prefer recent':>16}"
      f"{'freshness check':>18}")
print("-" * 61)
st = {}
for s in (0.0, 0.10, 0.25, 0.50, 0.75):
    a = run(800, stale_rate=s)[0]
    b = run(800, "recency", stale_rate=s)[0]
    c = run(800, "verified", stale_rate=s)[0]
    st[s] = (a, b, c)
    print(f"{s:>13.0%}{a:>14.1%}{b:>16.1%}{c:>18.1%}")

print()
print()
print("And what retrieving more entries does, which is the other knob teams")
print("reach for. 800 entries, no eviction.")
print()
print(f"{'retrieved k':>13}{'accuracy':>11}{'context entries':>18}")
print("-" * 42)
kk = {}
for k in (1, 3, 5, 10, 20):
    kk[k] = run(800, k=k)[0]
    print(f"{k:>13}{kk[k]:>11.1%}{k:>18}")

print(f"""
The first table refutes the thing this listing was written to show, so start
there.

The outline predicted a non-monotone curve: memory helping up to a point and then
degrading as stale entries crowded the retrieval. It does not. With no eviction at
all, accuracy rises from {tab[0][0]:.1%} at zero entries to {tab[3000][0]:.1%} at
{3000} -- monotonically, at every size swept. **Accumulating memory without
curating it does not become net harmful**, and the common advice to prune
aggressively is not supported by this measurement.

What IS supported is in the columns rather than the rows. At {50} entries the
three policies differ by {max(tab[50]) - min(tab[50]):.1%}; at {3000} they differ
by {max(tab[3000]) - min(tab[3000]):.1%}. **The value of curation scales with
memory size**, from negligible to decisive, which means a policy that was
correctly judged unnecessary when the store was small becomes the largest
available lever once it is not.

The second table shows why both things are true at once, and it is the useful
decomposition.

As memory grows, the share of queries with NO matching entry collapses from
{split[50][0]:.1%} to {split[3000][0]:.1%} -- that is the benefit, and it is
large. The share answered from a FRESH match rises from {split[50][1]:.1%} to
{split[3000][1]:.1%}.

And the share where a STALE entry outranked everything rises from
{split[50][2]:.1%} to {split[3000][2]:.1%}.

Both grow. The good grows faster, so the net is positive -- but by {3000} entries,
**a third of all queries are being answered from an entry that was true when it
was written and is not now**, and the agent has no signal that this is happening.
It is not answering "I do not know"; it is answering confidently from a source
that looks authoritative because it matched.

That is the failure this chapter is about, and note that it is invisible in the
accuracy column. A team watching accuracy rise as its memory grows has no
indication that a third of its hits are stale, and the first symptom will be a
class of confidently wrong answers that correlates with how long the system has
been running.

The third table says how much staleness the design tolerates. At {800} entries
with nothing stale, all three policies land near {st[0.0][0]:.1%} -- curation buys
nothing when there is nothing to curate. At {0.75:.0%} stale, no eviction gives
{st[0.75][0]:.1%} and a freshness check gives {st[0.75][2]:.1%}.

**Curation is not a memory-size intervention. It is a staleness intervention**,
and the two get confused because staleness accumulates with size. The right
trigger for investing in it is a measurement of how fast your facts go stale, not
of how many you have.

Note also that preferring recent entries -- the cheap heuristic, requiring no
freshness signal -- recovers a meaningful part of the gap: {st[0.5][1]:.1%} against
no-eviction's {st[0.5][0]:.1%} and a real check's {st[0.5][2]:.1%} at
{0.5:.0%} stale. Recency is a proxy for freshness and it is available when nothing
else is.

The last table is the other knob teams reach for, and it is the weakest of the
three. Retrieving {20} entries instead of {5} buys
{kk[20] - kk[5]:+.1%} while quadrupling the context those entries occupy. Compare
that with the freshness check's {tab[800][2] - tab[800][0]:+.1%} at the same store
size and no additional context at all.

**Retrieving more is a way to spend context to partially compensate for ranking
you do not trust**, and it is dominated by fixing the ranking. It also runs
directly into part:15's cost model, since every retrieved entry is context that
every subsequent step of the run must carry.

So the practical ordering, which is not the one the chapter set out to argue:

Do not prune to keep memory small. The measurement says size helps.

Do track staleness, because it is the variable that decides everything and it is
not visible in accuracy.

Attach a freshness signal to entries and use it in ranking. It was worth
{tab[3000][2] - tab[3000][0]:+.1%} at {3000} entries here, more than any other
intervention measured.

And if you have no freshness signal, rank by recency, which recovers a useful
fraction of it for free.""")
```

The second listing separates the mechanisms.

```python {tier=A name=three-memories}
"""Three things are called memory, and they are not substitutes.

The word covers at least three mechanisms that solve different problems:

  the CONTEXT -- the raw history of this run, carried forward verbatim
  the SCRATCHPAD -- derived facts the agent wrote down deliberately
  the STORE -- what survives between runs and is retrieved

Teams reason about "adding memory" as one decision, which produces the two
predictable mistakes: extending the context to fix something a scratchpad would
fix, and adding a retrieval store to fix something the context would fix.

This listing gives an agent three distinct needs and each mechanism in turn, and
measures which mechanism addresses which need (eq:three-memories).
"""
import numpy as np

rng = np.random.default_rng(2213)

N = 60000
K = 14                  # steps in a run
CTX = 6                 # steps of raw history the model attends to reliably
DILUTE = 0.020          # per-entry loss of recall as context fills
P_COMPOSE = 0.88        # combining facts inside one pass
P_LOOKUP = 0.985        # reading one recorded fact


def run(need, context=True, scratchpad=False, store=False, ctx=CTX, k=K):
    """`need` selects which kind of dependency each step has:
      'recent'  -- a fact produced a few steps ago
      'distant' -- a fact produced early in this run
      'derived' -- a value that must be recomposed from three earlier facts
      'prior'   -- a fact established in a PREVIOUS run
    """
    ok = np.ones(N, dtype=bool)
    for i in range(k):
        if need == "recent":
            dist = rng.integers(1, 4, size=N)
        elif need == "distant":
            dist = rng.integers(1, k + 1, size=N)
        else:
            dist = np.full(N, 1)

        if need == "prior":
            # Nothing in this run contains it. Only a store can supply it.
            got = np.full(N, store)
            p = np.where(got, P_LOOKUP, 0.25)
        elif need == "derived":
            if scratchpad:
                # Written down once; every later use is a single lookup.
                p = np.full(N, P_LOOKUP)
            else:
                # Recomposed from three facts inside one forward pass.
                p = np.full(N, P_COMPOSE ** 2)
                if not context:
                    p = p * 0.5
        else:
            in_ctx = context & (dist <= ctx)
            # Recall degrades as the window fills, even inside it.
            recall = np.clip(P_LOOKUP - DILUTE * np.minimum(i, ctx), 0.2, 1.0)
            p = np.where(in_ctx, recall,
                         np.where(store, P_LOOKUP * 0.9, 0.30))
        ok &= rng.random(N) < p
    return float(ok.mean())


NEEDS = ["recent", "distant", "derived", "prior"]
CONFIGS = [
    ("context only", dict(context=True)),
    ("context + scratchpad", dict(context=True, scratchpad=True)),
    ("context + store", dict(context=True, store=True)),
    ("all three", dict(context=True, scratchpad=True, store=True)),
]

print(f"A {K}-step run. The model attends reliably to the last {CTX} steps of raw")
print(f"history, with recall degrading {DILUTE:.1%} per entry as the window")
print("fills. Each row is a kind of dependency the steps have.")
print()
print(f"{'dependency':>13}" + "".join(f"{n:>22}" for n, _ in CONFIGS))
print("-" * 101)
tab = {}
for need in NEEDS:
    row = {}
    for name, cfg in CONFIGS:
        row[name] = run(need, **cfg)
        tab[(need, name)] = row[name]
    print(f"{need:>13}" + "".join(f"{row[n]:>22.1%}" for n, _ in CONFIGS))

print()
print()
print("The wrong fix, priced. For each dependency, what does EXTENDING THE")
print("CONTEXT buy, against the mechanism that actually addresses it?")
print()
print(f"{'dependency':>13}{'ctx 6':>9}{'ctx 14':>9}{'ctx 30':>9}"
      f"{'right fix':>24}{'that fix':>11}")
print("-" * 76)
fixes = {"recent": ("nothing needed", dict(context=True)),
         "distant": ("add a store", dict(context=True, store=True)),
         "derived": ("add a scratchpad", dict(context=True, scratchpad=True)),
         "prior": ("add a store", dict(context=True, store=True))}
ext = {}
for need in NEEDS:
    a = run(need, context=True, ctx=6)
    b = run(need, context=True, ctx=14)
    c = run(need, context=True, ctx=30)
    label, cfg = fixes[need]
    d = run(need, ctx=6, **cfg)
    ext[need] = (a, b, c, d)
    print(f"{need:>13}{a:>9.1%}{b:>9.1%}{c:>9.1%}{label:>24}{d:>11.1%}")

print()
print()
print("What a scratchpad costs and saves on a 'derived' workload, as the number")
print("of times a derived value is reused grows.")
print()
print(f"{'reuses':>8}{'recompute each time':>22}{'write once, read':>19}"
      f"{'gain':>9}")
print("-" * 58)
re_tab = {}
for r in (1, 2, 4, 8, 14):
    a = run("derived", context=True, k=r)
    b = run("derived", context=True, scratchpad=True, k=r)
    re_tab[r] = (a, b)
    print(f"{r:>8}{a:>22.1%}{b:>19.1%}{b - a:>+9.1%}")

print()
print()
print("And how context dilution changes the picture -- the term that makes a")
print("longer window stop helping.")
print()
print(f"{'dilution':>10}{'ctx 6':>10}{'ctx 14':>10}{'ctx 30':>10}{'best':>9}")
print("-" * 49)
dl = {}
for d in (0.0, 0.01, 0.02, 0.04, 0.08):
    DIL_SAVE = DILUTE
    globals()["DILUTE"] = d
    row = [run("distant", context=True, ctx=c) for c in (6, 14, 30)]
    globals()["DILUTE"] = DIL_SAVE
    dl[d] = row
    print(f"{d:>10.0%}" + "".join(f"{v:>10.1%}" for v in row)
          + f"{[6, 14, 30][int(np.argmax(row))]:>9}")

print(f"""
The first table is the argument for refusing the umbrella term, and it is a
diagonal.

A dependency on a RECENT fact is handled by the context and by nothing else:
{tab[('recent', 'context only')]:.1%} with context alone,
{tab[('recent', 'all three')]:.1%} with all three mechanisms. Adding a scratchpad
or a store buys nothing, because the fact is already there.

A DERIVED value -- one that must be recomposed from several earlier facts -- goes
from {tab[('derived', 'context only')]:.1%} to
{tab[('derived', 'context + scratchpad')]:.1%} with a scratchpad, and a store does
nothing for it ({tab[('derived', 'context + store')]:.1%}). The context contains
everything needed; what it does not contain is the RESULT, so every use pays the
composition again.

A PRIOR fact -- established in an earlier run -- is {tab[('prior', 'context only')]:.1%}
without a store and {tab[('prior', 'context + store')]:.1%} with one. No amount of
context or scratchpad reaches it, because it is not in this run.

**Three mechanisms, three needs, one match each.** Calling them all "memory"
guarantees that a team will reach for whichever one it already has, and the table
says that is right one time in three.

The second table prices the wrong fix, and its first row is the result worth
carrying away.

Extending the context from {6} to {14} steps takes the RECENT case from
{ext['recent'][0]:.1%} to {ext['recent'][1]:.1%}. **A longer window made recall of
recent facts worse.** Not neutral -- worse, by
{ext['recent'][0] - ext['recent'][1]:.1%}.

The mechanism is dilution: recall degrades as the window fills, and it degrades
for everything in the window, including the things that were being recalled
perfectly well before. A longer context is not a superset of a shorter one; it is
a different retrieval problem over a larger candidate set, and part:7's attention
arithmetic is why.

That single row explains a very common production experience -- moving to a
longer-context model and finding some behaviours got worse -- and it says the fix
is not more context.

Down the rest of the column: extending the context does nothing at all for
DERIVED ({ext['derived'][0]:.1%} to {ext['derived'][2]:.1%} across a fivefold
window increase) and nothing for PRIOR ({ext['prior'][2]:.1%} at {30} steps of
history). The right fixes, at the ORIGINAL context length, deliver
{ext['derived'][3]:.1%} and {ext['prior'][3]:.1%}.

**The right mechanism at a small context beats the wrong mechanism at a large
one**, in every row, by a wide margin.

The third table says when a scratchpad is worth writing, and the answer is "almost
always, and increasingly".

At one reuse, writing the derived value down instead of recomposing it buys
{re_tab[1][1] - re_tab[1][0]:+.1%}. At fourteen reuses it buys
{re_tab[14][1] - re_tab[14][0]:+.1%}, taking the run from
{re_tab[14][0]:.1%} to {re_tab[14][1]:.1%}.

The reason is the same exponent that has governed this whole part. Recomposing
pays {P_COMPOSE:.0%}-squared every time the value is needed, so the cost is
geometric in reuses. Writing it once converts every subsequent use into a lookup
at {P_LOOKUP:.1%}. **A scratchpad is not a note-taking convenience. It is a way of
removing a repeated composition from the exponent**, which is ch:ag-react's
thought-as-memory observation with a number attached.

The last table is the one that decides whether a longer window helps at all, and
it isolates the term that everything else in this chapter has been working around.

With NO dilution, a longer window is strictly better: {dl[0.0][0]:.1%} at {6}
steps against {dl[0.0][2]:.1%} at {30}. The naive intuition is correct in that
world. At {0.02:.0%} dilution per entry the same comparison is
{dl[0.02][0]:.1%} against {dl[0.02][2]:.1%} -- still better, and both are now
poor. At {0.08:.0%} nothing works at any window size.

So the value of context length is entirely a function of how well recall holds up
across the window, and that is a property of the model rather than of the
architecture. **Context length is a capability you should measure on your model
rather than a resource you should assume**, and the measurement is cheap: place a
fact at varying distances and ask for it back.

The practical summary is four rules, one per row of the first table.

For facts produced a few steps ago: nothing to do, and do not lengthen the window.

For facts produced early in a long run: promote them out of the raw history into a
store, because the window will not hold them and dilution punishes trying.

For values that get recomputed: write them down once. The gain scales with reuse
count and it is the largest single number in this listing.

For anything that must survive the run: it needs a store, and there is no
substitute -- which is where part:12's retrieval material applies directly, with
the previous listing's staleness caveat attached.""")
```

## 9. Practical Example

The first listing gives an agent a memory store covering $200$ topics. It retrieves five entries
per query. When an entry has gone stale, it misleads the agent $80\%$ of the time.

```
  entries   no eviction   prefer recent   freshness check
---------------------------------------------------------
        0         56.0%           55.2%             54.5%
       50         58.1%           59.6%             60.4%
      200         58.7%           60.2%             68.8%
      800         66.5%           69.0%             81.8%
     3000         67.8%           75.6%             92.0%
```

This contradicts what the listing was written to show. There is no curve that rises and then
falls. With no curation at all, accuracy goes up at every size tested. **Piling up memory without
curating it does not end up doing net harm.** The common advice to delete aggressively is not
supported here.

What *is* supported shows up in the columns. At fifty entries, the three policies differ by
$2.3$ points. At three thousand, they differ by $24.2$. **The value of curation grows with size**
({{eq:curation-scales-with-size}}).

Breaking the outcomes down shows why both statements are true:

```
  entries   no match   fresh match   stale on top
-------------------------------------------------
       50      81.0%         13.2%           5.8%
      200      55.3%         28.6%          16.1%
      800      20.5%         52.0%          27.5%
     3000       3.5%         62.4%          34.1%
```

"No match" collapses from $81.0\%$ to $3.5\%$. That is the benefit of a bigger store. "Stale on
top" rises from $5.8\%$ to $34.1\%$. Both change, but the good change is bigger than the bad one.

Still, by three thousand entries, **a third of all queries are answered from an entry that was
true when written and is not true now**. The agent has no signal of this. It is not saying "I do
not know". It is answering confidently from something that matched. You cannot see this share in
an accuracy column that is going up. The first symptom will be a group of confidently wrong
answers. That group will get bigger the longer the system has been running.

If you keep size fixed and vary only staleness, you isolate the real trigger:

```
  stale share   no eviction   prefer recent   freshness check
-------------------------------------------------------------
           0%         86.1%           84.3%             86.9%
          25%         71.5%           75.3%             83.4%
          75%         46.8%           55.1%             74.1%
```

When nothing is stale, curation buys nothing. **Curation fixes staleness, not size.** People mix
the two up because staleness builds up as the store grows. Note that ranking by recency — which
you can do even with no freshness signal — recovers a useful part of the gap.

Retrieving more entries is the other knob teams reach for. It is the weakest:

```
  retrieved k   accuracy   context entries
------------------------------------------
            1      60.9%                 1
            5      65.3%                 5
           20      68.1%                20
```

Making $k$ four times bigger buys only $+2.8$ points, and it makes those entries take up four
times as much context. Compare that with the freshness check's $+15.3$ at the same store size,
with no extra context. In plain words: fetching more is a poor substitute for ranking better.

The second listing separates the mechanisms. The result is a diagonal:

```
   dependency    context only   ctx + scratchpad    ctx + store    all three
----------------------------------------------------------------------------
       recent           20.8%              21.2%          20.8%        21.1%
      distant            0.0%               0.0%          19.6%        19.3%
      derived            2.7%              81.2%           2.8%        80.8%
        prior            0.0%               0.0%          81.1%        81.0%
```

A recent fact is handled by the context and nothing else. A derived value goes
$2.7\% \to 81.2\%$ with a scratchpad, and gains nothing from a store. A fact from a prior run
is answered $0\%$ of the time without a store and $81.1\%$ with one. **Three needs, three
mechanisms, one match each** ({{eq:three-memories}}). So if you call them all "memory", a team
reaches for whichever one it has, and that choice is right only one time in three.

Here is the wrong fix, with its price:

```
   dependency    ctx 6   ctx 14   ctx 30               right fix   that fix
----------------------------------------------------------------------------
       recent    21.0%    10.5%    10.4%          nothing needed      20.9%
      distant     0.0%    10.4%    10.5%             add a store      19.4%
      derived     2.8%     2.7%     2.7%        add a scratchpad      80.9%
        prior     0.0%     0.0%     0.0%             add a store      80.7%
```

The first row is the result to remember. **Extending the window from six to fourteen made recall
of recent facts worse**, $21.0\% \to 10.5\%$. That happened because dilution applies to
everything in the window, including what was already working
({{eq:longer-window-hurts-recent}}). And extending does nothing at all for derived or prior
facts. For those, the right mechanism at the *original* window size delivers $80.9\%$ and
$80.7\%$.

**The right mechanism with a small context beats the wrong mechanism with a large one** in every
row.

Here is the scratchpad's value against the number of reuses:

```
  reuses   recompute each time   write once, read     gain
----------------------------------------------------------
       1                 77.4%              98.6%   +21.1%
       4                 36.3%              94.2%   +57.9%
      14                  2.8%              80.7%   +77.9%
```

It gives $+21.1$ points with a single reuse and $+77.9$ with fourteen
({{eq:scratchpad-removes-an-exponent}}). It breaks even at less than one reuse. So this is the
cheapest clear win in the part.

And here is what decides whether a longer window helps at all:

```
  dilution     ctx 6    ctx 14    ctx 30     best
-------------------------------------------------
        0%      0.1%     80.8%     81.2%       30
        2%      0.0%     10.5%     10.6%       30
        8%      0.0%      0.0%      0.0%        6
```

With no dilution, the simple intuition holds and longer is better. **Context length is a
capability you measure on your own model, not a resource you can assume.** The measurement is
cheap. Place a fact at different distances back, and ask the model for it.

## 10. Production Considerations

Classify your dependencies before you add anything. Take a sample of traces (records of agent
runs). Label each step's need as recent, distant, derived, or prior. That histogram tells you
which mechanism to build. {{sec:9-practical-example}} shows that choosing out of habit is right
only a third of the time.

Write derived values to a structured scratchpad with stable keys. It breaks even at less than
one reuse, and the gain grows geometrically after that.

Do not extend the context to fix a memory problem. First measure how well your model recalls
facts at different distances. Remember that extending weakens what was already working.

Do not prune a store just to keep it small. Size helps; staleness hurts. Prune for staleness, or
better, rank for it.

Attach a validity signal when you write each entry, and use it for ranking rather than deletion.
Where none exists, rank by recency.

Track the *stale-on-top* share, not just accuracy. It was $34.1\%$ at three thousand entries
while accuracy was rising. It is the metric that would have warned you.

Treat memory writes that come from untrusted content as privileged
({{cite:greshake2023indirect}}). A store is persistent, shared, and trusted because it is yours.
That is exactly why an attacker wants into it.

## 11. Common Mistakes

**Treating "memory" as one decision.** There are three mechanisms for three needs, one match each
({{eq:three-memories}}).

**Extending the context window to improve recall.** It weakens recall of everything already
inside ({{eq:longer-window-hurts-recent}}). Here it cost $-10.5$ points.

**Recomputing derived values instead of recording them.** Recording breaks even at less than one
reuse.

**Pruning a store to keep it small.** Accuracy rose steadily with size. The problem is staleness,
not volume.

**Letting the scratchpad turn into prose in the history.** Without stable keys, it decays into
ordinary context. It loses the addressability that made it work.

**Judging memory by accuracy alone.** The stale-on-top share grew to a third while accuracy
improved.

**Retrieving more entries to make up for bad ranking.** That gave $+2.8$ points for $4\times$
the context. Fixing the ranking gave $+15.3$.

## 12. Failure Modes

*Confident staleness.* An out-of-date entry ranks above a current one, and the agent answers
from it. There is no error and no sign of doubt. The rate grows as the store grows.

*Self-poisoning.* The agent records a wrong inference as a fact. Later it retrieves it and trusts
it, because it wrote it. This is {{ch:rsn-self-consistency}}'s correlation, made permanent.
Ranking by recency and time-based freshness checks do not catch it.

*Context dilution after a window upgrade.* Behaviours that used to work get worse. The change
that caused it looks like a pure improvement.

*Injected memory.* Content read from an untrusted source is written to the store. Later it is
retrieved as a trusted fact ({{cite:greshake2023indirect}}).

*Scratchpad drift.* Keys change between runs, or between versions of the prompt. Lookups then
miss without any error, and the agent quietly recomputes. The win disappears and nothing tells
you.

## 13. Alternatives

**No store at all.** Some tasks happen in a single run and need no knowledge from earlier runs.
There, the context and a scratchpad cover everything. A store would only add a staleness problem
for no benefit.

**External state instead of memory.** The agent can query a real database as a tool. That is a
store with a schema, clear rules about what is valid, and freshness guarantees that someone else
maintains. Where your domain has one, use it.

**{{part:12}}'s full retrieval stack.** The store *is* retrieval. Hybrid search, reranking and
chunking all apply directly.

**Summarising instead of extending.** You can compress the history rather than lengthen the
window. This trades dilution for information loss: you lose detail instead of losing focus. It is
worth measuring against {{eq:dilution-penalty}} rather than assuming it is better.

**Structured state objects.** Replace free-text memory with typed fields that the agent reads and
writes, like a form with named boxes. You lose generality, but you remove the ranking problem
completely. It is the right answer whenever you can list all the kinds of state in advance.

## 14. Evaluation

Measure recall against distance for your model. Place a fact $d$ steps back and ask for it later.
That curve is {{eq:dilution-penalty}}, and it settles every question about context length.

Report how retrievals split across outcomes — no match, fresh on top, stale on top — not just
accuracy. The third column is the one that fails without any warning.

Measure the stale fraction of your store directly. Sample some entries and check whether they are
still true. That fraction is what should trigger curation, and you cannot infer it from size.

Measure the scratchpad hit rate: how often a lookup for a recorded key succeeds. A falling hit
rate means keys are drifting. You will not see it in end-to-end accuracy.

Finally, evaluate at the store size you will have in a year, not the one you have now. The gap
between policies grew tenfold between fifty and three thousand entries.

## 15. Advanced Concepts

**Estimating validity at write time.** The strongest curation signal is an expiry date attached
when the entry is written. For many kinds of fact, you can work one out. A price, a schedule and
a headcount each change at a known rate. Estimating this automatically is doable, but it is
rarely done. {{maturity:EMERGING}}.

**Detecting contradictions at write time.** A new entry that contradicts an existing one is the
strongest possible sign that something is stale. It turns the problem from ranking into
reconciliation — deciding which entry to believe. The hard part is that you need a way to tell
when two pieces of free text contradict each other.

**Provenance as a first-class field.** *Provenance* means where a belief came from. Record *why*
each entry is believed: observed, derived, or read from an untrusted source. One schema change
then addresses both the self-poisoning and the injection failure modes. It also makes the trust
decision explicit instead of hidden.

**Memory as process supervision.** {{ch:ag-planning}} noted that verified checkpoints are free
labels for each step of a process. A scratchpad of values that were derived and later confirmed
is the same thing. An agent that records and verifies its work produces
{{ch:rsn-supervision}}'s step-level training data as a side effect.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-react}}'s "thought as memory" observation is {{eq:scratchpad-removes-an-exponent}} with a
number attached. A thought that records a combined value turns every later use into a lookup.

{{ch:ag-planning}}'s checkpoint and this chapter's scratchpad are the same mechanism at different
sizes. They should share a format. A verified state is both a restore point and a recorded fact.

{{ch:ag-loop}}'s deduplication is a scratchpad of failed actions.
{{eq:context-change-breaks-loops}} requires that the context after a failure be different from
the context before. Recording failures meets that requirement.

{{part:12}}'s retrieval is the store, and {{part:7}}'s attention is the reason
{{eq:dilution-penalty}} exists.

Coming up: {{ch:ag-recovery}} uses the record of failed approaches. {{ch:ag-termination}} uses the
scratchpad as the structure a budget hangs from. {{ch:ag-security}} treats memory writes as a
privileged operation.

## 17. Exercises

1. Use {{eq:dilution-penalty}} to compute the window-extension threshold. Use your own histogram
   of dependency distances and a measured $\lambda$. Should you extend?

2. In the second listing, make the scratchpad keys drift between steps with some probability.
   Find the drift rate at which the scratchpad stops beating recomputation.

3. Add self-poisoning to the first listing: entries written from a failed inference are wrong
   from the start. Show that ranking by recency does not help. Say what would help.

4. Sweep `RANK_NOISE` in the first listing. At what ranking quality does the stale-on-top share
   stop growing with store size?

5. Implement contradiction detection: a new entry on a topic marks older entries on that topic as
   suspect. Measure it against the freshness check.

6. Take a real agent trace. Put every step's dependency into one of the four categories. What
   does the histogram tell you to build?

## 18. Interview Questions

1. Name three things called "memory", and the failure each one fixes.

2. Why can a longer context window make an agent worse?

3. When is it worth writing a derived value to a scratchpad?

4. Your memory store keeps growing and accuracy keeps improving. What are you not measuring?

5. Should you prune an agent's memory? What decides it?

6. Why is writing retrieved content to memory a security decision?

## 19. Research Questions

1. Can you estimate an entry's validity at write time from the type of fact? How much of the
   freshness check's benefit does that recover?

2. Does detecting contradictions in free-text memory beat ranking by recency? At what cost?

3. In a real store, how much staleness comes from time passing, and how much from self-poisoning?
   Is there any signal that tells them apart?

4. Is there a summarisation policy that beats window extension under {{eq:dilution-penalty}}? How
   does its information loss compare with dilution?

5. Do checkpoint and scratchpad records make usable process-supervision data
   ({{ch:rsn-supervision}}), given that the agent itself generated and verified them?

## 20. Chapter Summary

Three mechanisms are called memory, and they cannot replace each other ({{eq:three-memories}}).
{{sec:9-practical-example}} measures a diagonal. Recent facts are the context's job ($20.8\%$
with context alone, $21.1\%$ with everything). Derived values are the scratchpad's job
($2.7\% \to 81.2\%$, unchanged by a store). Facts from earlier runs are the store's job
($0\% \to 81.1\%$).

**Extending the context window made recall of recent facts worse**: $21.0\%$ to $10.5\%$ when
going from six steps to fourteen. That is because dilution applies to everything inside
({{eq:longer-window-hurts-recent}}). The right mechanism with a small context beat the wrong
mechanism with a large one in every row.

A scratchpad takes a combination out of the exponent ({{eq:scratchpad-removes-an-exponent}}). It
gave $+21.1$ points at one reuse and $+77.9$ at fourteen, and it breaks even below one reuse. It is
the cheapest clear win in {{part:17}}.

The store listing disproved its own hypothesis. With no curation, accuracy rose steadily with
store size, $56.0\% \to 67.8\%$. So the instinct to prune is wrong. What grows with size is the
*value of curation*: a $2.3$-point gap between policies at fifty entries, and $24.2$ at three
thousand ({{eq:curation-scales-with-size}}). Curation also fixes staleness rather than size: when
nothing is stale, all policies tie.

The failure to watch for is invisible in accuracy. At three thousand entries, $34.1\%$ of queries
were answered from an entry that was true when written and is not true now
({{eq:memory-turns-over}}). The agent answered confidently, from a source that matched, while the
accuracy column went up.

## 21. Further Reading

{{cite:shinn2023reflexion}} for episodic memory of failures. This is the scratchpad's third use,
and the one with a published result behind it.

{{part:12}} in full, because the store is a retrieval system and everything there applies — with
this chapter's staleness term added.

{{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} for long-horizon environments. In those,
dependencies really do reach back over many different distances, which is when these
distinctions start to matter.

{{cite:greshake2023indirect}} for why memory writes are privileged, a topic taken up in
{{ch:ag-security}}.
