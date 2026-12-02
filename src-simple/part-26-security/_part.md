---
id: part-26-intro
status: draft
---

## What this part is for

{{part:25}} asked whether the system works. This part asks a different question: what happens
when somebody wants it *not* to work?

**AI security differs from ordinary software security in exactly one way, and everything else
follows from it: there is no parser.** A *parser* is the part of a program that reads input and
sorts it into pieces with fixed roles, such as "this is a command" and "this is just data".

Think of a database query with parameters. The database is told, by the structure of the query
itself, which bytes are code and which are data. Nothing inside the data can move that line. A
language model has no such line. It receives one long sequence of tokens (the small chunks of
text a model reads). In a typical agent's context, **79% of the tokens are content the system did
not write**: web pages, emails, tool results. The model cannot tell any of that apart
from the system prompt, the instructions its builders wrote, except by where it sits. And "where
it sits" is a habit the model learned in training, not a wall.

So the oldest promise in application security turns upside down. In SQL, in a shell, in HTML, an
attacker who controls the data controls only data. **In a prompt, an attacker who controls the
data controls what the system tries to do.**

> **The rule this part follows: a control that an attacker can search their way around is a
> cost-raiser, not a boundary.** A *boundary* stops an attack outright. A *cost-raiser* only
> makes it slower or more expensive. Every chapter separates the two, puts a price on each, and
> reports how much usefulness a real boundary costs you. Nothing here is free. A design shown
> without its usefulness column will be reversed the first time it blocks something real.

## Where the numbers land

Here are the headline numbers, each explained in the chapter beside it.

| what | number | chapter |
|---|---|---|
| Share of an agent context that is untrusted | **$79\%$** | {{ch:sec-threat-model}} |
| Attack surface at 4 sources × 8 sinks, then 8 × 16 | **32** then **128** | {{ch:sec-threat-model}} |
| Detection stack success at 1 attempt, then 100 | **$12.33\%$** → **$100\%$** | {{ch:sec-threat-model}} |
| Capability stack success at 1 attempt, then 1000 | **$0.2436\%$** → **$0.2436\%$** | {{ch:sec-threat-model}} |
| Sessions one poisoned document reaches in 90 days | **141,372** | {{ch:sec-prompt-injection}} |
| Cost per compromise, indirect against direct | **\$0.0006** vs **\$0.0040** | {{ch:sec-prompt-injection}} |
| Output scanning against leaks, then hijacks | **$88\%$** then **$4\%$** | {{ch:sec-prompt-injection}} |
| Jailbreak success, plain English against base64 | **0.06** against **0.53** | {{ch:sec-jailbreaks}} |
| Uncovered capability domains, once the lag is steady | **5.8**, constant | {{ch:sec-jailbreaks}} |
| Guardrail alarms that are wrong at a 0.3% base rate | **$94\%$** | {{ch:sec-jailbreaks}} |
| Legitimate users refused per prevented harm | **41** | {{ch:sec-jailbreaks}} |
| Extraction of a single-occurrence secret, 1.5B → 400B | **0.082** → **0.333** | {{ch:sec-data-leakage}} |
| Memorisation's share of leaked records | **$2.9\%$** | {{ch:sec-data-leakage}} |
| Cache cross-tenant exposure, measured against reported | **433 : 1** | {{ch:sec-data-leakage}} |
| Reachable records outside the requester's entitlement | **$99.96\%$** | {{ch:sec-tool-abuse}} |
| `search + email` damage against the sum of its parts | **14.0** against **3.0** | {{ch:sec-tool-abuse}} |
| Damage that is permanent, not recoverable | **$57\%$** | {{ch:sec-tool-abuse}} |
| Cost to poison 1% of a dataset, any size | **\$6,000** | {{ch:sec-poisoning}} |
| Targeted backdoor against broad degradation | **\$1** against **\$36,000** | {{ch:sec-poisoning}} |
| Composite supply-chain trust over eight links | **0.5570** | {{ch:sec-poisoning}} |
| Approval time per item at a per-call gate | **0.7 seconds** | {{ch:sec-permissions}} |
| Authority the user holds, against what executes | **0.08** against **1.00** | {{ch:sec-permissions}} |

A *sink* is any place where the system can cause an effect, such as sending an email. Notice
the detection rows: an attack that gets through 12.33% of the time on one try gets through every
time with 100 tries. The capability row does not move.

## The organising idea

**Every chapter finds a control aimed at something that is not where the danger is.**

The earlier parts each had their own version of this. {{part:22}}'s measuring tool was silent.
{{part:23}}'s pointed at the wrong quantity. {{part:24}}'s reported numbers without putting
limits on them. {{part:25}}'s was precise about something next door to what mattered. This
part's controls are correct and well built, but they measure the wrong thing.

```text
   CHAPTER                  THE CONTROL BOUNDS          THE DANGER IS IN
   ──────────────────────   ─────────────────────────   ────────────────────────
   221 threat model         the probability             the set of reachable sinks
   222 prompt injection     the request channel         a document written last year
   223 jailbreaks           one prompt                  a domain nobody covered
   224 data leakage         the weights                 the cache, the log, the index
   225 tool abuse           the code, and the call      the credential, and the sequence
   226 poisoning            the artefact's identity     the artefact's contents
   227 permissions          the acting identity         the principal chain
```

Read the right-hand column from top to bottom. None of those dangers is exotic. And none is what
the matching control was built for. That is because each control was borrowed from an older
threat model, where the thing in the left-hand column really *was* the danger. Sandboxes were
built for untrusted code. Signatures were built to stop someone swapping one file for another.
Rate limits were built for attackers who send lots of requests. **All of them are correct about
the world they came from.** The world changed underneath them.

## The three through-lines

**First: detection limits a probability, capability limits a set, and only the second survives
repeated attempts.**

Detection means trying to spot an attack and block it. Capability limits mean taking away what
the system can do at all. This is the result the whole part rests on, and it comes back in every
chapter:

| Chapter | The detector | Its asymptote | The capability limit |
|---|---|---|---|
| {{ch:sec-threat-model}} | four stacked filters | $\to 100\%$ at 100 tries | $0.2436\%$, flat |
| {{ch:sec-prompt-injection}} | injection classifier | searched around | tool allow-list |
| {{ch:sec-jailbreaks}} | guardrail at 58% | $0.0\%$ at 30 tries | refuse the capability |
| {{ch:sec-poisoning}} | six poison detectors | miss $14.6\%$ of targeted | re-host the corpus |
| {{ch:sec-permissions}} | a human reviewer | $0.7$ s per item | attenuate at the hop |

The *asymptote* column shows where each detector ends up as the attacker keeps trying. Why does
detection fail like this? **A blocked attempt is information.** So any control the attacker can test against will
fail in the end, at a speed set by how many attempts they get. And
{{cite:zou2023universal}} showed that attacks *transfer*: an attack built against one model often
works on another. So the attacker can do their practice somewhere else, not on your platform,
where you would never see it.

**Second: the fixes that work are subtractions, and they never look like security work.**

| Chapter | The expensive control | The cheap subtraction |
|---|---|---|
| {{ch:sec-prompt-injection}} | an output scanner | delete the session token from the prompt |
| {{ch:sec-jailbreaks}} | a better guardrail | do not connect the capability |
| {{ch:sec-data-leakage}} | DP-SGD at 22 units | key the cache by tenant, 0.4 units |
| {{ch:sec-tool-abuse}} | approving 20,640 calls | remove a tool |
| {{ch:sec-poisoning}} | six detection methods | re-host the corpus |

In every row, the subtraction wins by a factor of ten or more. It takes days rather than
quarters. And it appears on no security roadmap. Why? Because a config change to a cache does
not look like a security control, and a classifier does.

**Third: every one of these problems is a product decision dressed up as a security problem.**

Whether the system acts at all. What goes in the prompt. How many tools are connected. Whether
the cache is shared between customers. Whether the training data is yours. What kinds of outcome
the system can produce. A product manager decides each of these, months before any security
review. And each one sets a limit on risk that no security control can reach afterwards.

**The biggest single move in this part is proposal-only execution. It cuts the blast radius, the
amount of damage one attack can do, from 100 to 3, and it is not a security control at all.**
With proposal-only execution, the system suggests actions and a person carries them out. It is a
decision about what the product does.

## What this part does not settle

**Correlated failure is assumed away everywhere.** The chapters treat layers as if they fail
independently: detection layers, links in a supply chain that share a source, and human
annotators and the judges trained on their labels. In reality these failures tend to happen
together. Every correction for that makes the picture worse, not better, and none of them is
measured here.

**There is no real data on attempt budgets.** The whole argument about detection against
capability depends on how many tries an attacker gets. This book found no published figures for
real attacks on products built on language models.

**The cost ratios are never stated.** In {{ch:sec-jailbreaks}}, the right guardrail threshold
moves by a factor of 40 depending on one ratio: how bad a harm is compared with how bad a wrong
refusal is. Nobody writes that ratio down. This is {{eq:f1-asserts-a-cost-ratio}} showing up
again, this time in a place where users pay for the assumption.

**The OWASP-style practitioner lists could not be cited.** These widely used industry lists
are the standard reference, but they are not arXiv preprints, so this book's source rule leaves
them out. The threat structure here is
built from first principles and from papers that were checked. The text says so wherever it
matters.

## How to read this part

{{ch:sec-threat-model}} holds up the other six. Its result on detection against capability is
used in every later chapter. It is the single most useful idea in the part to take elsewhere.

If you are shipping an agent this quarter, read {{ch:sec-tool-abuse}} and {{ch:sec-permissions}}
together. They reach the same advice, gate outcomes rather than single calls, from two separate
directions: one from how tools combine, one from what human reviewers can actually handle. That
two separate lines of reasoning agree is the strongest signal in the part.

If you run a retrieval system, look at {{ch:sec-prompt-injection}} and {{ch:sec-data-leakage}}.
Between them they contain four fixes that each take under a week: key the cache by tenant (so
one customer's cached answers never reach another), redact at emit, filter before ranking, and
trim the prompt.

On the numbers here, those four beat everything else in the part put together.
