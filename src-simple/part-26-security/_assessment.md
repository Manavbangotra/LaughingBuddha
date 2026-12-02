---
id: part-26-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes. The
assignment is a **boundary audit**. This part's rule was that a control an attacker can search
around only raises their cost; it is not a true boundary. The most common finding in practice is
that a system's architecture diagram shows a boundary where there is none. The challenge problems
are open-ended. The interview section lists what to rehearse.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**The threat model**

1. Why can prompt injection not be solved the way SQL injection was? Name the difference in
   structure, not just the difficulty.
2. State {{eq:instructions-and-data-share-a-channel}}. What is the effective privilege of a
   prompt (what it can make the system do)? What is its effective trust (how far you can rely on
   it)?
3. Compute the attack surface for 4 untrusted sources and 8 sinks. What does adding one tool
   cost?
4. Four detection layers miss 12.33% of a fixed attack. What is their miss rate against 100
   attempts, and why?
5. State {{eq:only-capability-limits-bound-the-damage}}. Why does the capability column stay the
   same between one attempt and a thousand?
6. {{cite:zou2023universal}} showed that attacks transfer between models. Why does that defeat
   rate limiting as a defence against injection?
7. Why is a security design shown without a utility (usefulness) column likely to be reversed?

**Prompt injection**

8. How many sessions does a single poisoned document reach in ninety days? Why is it not
   rate-limited?
9. Why is a 25-document campaign more expensive *per compromise* than a 1-document one?
10. State {{eq:the-attacker-need-not-be-present}}. Which controls does it make useless, and what
    do those controls have in common?
11. Deleting the poisoned source still leaves 1.22 firings-equivalent of the attack. Where?
12. State {{eq:leaking-is-bounded-by-context-hijacking-is-not}}. Which limit is a design setting
    you control, and which is a roadmap item?
13. Why does output scanning catch 88% of leaks but only 4% of hijacks?
14. State {{eq:sanitisation-covers-only-what-you-own}}. What is the most that scanning at ingest
    time (when content first enters) can catch, and what sets that ceiling?

**Jailbreaks and guardrails**

15. Explain the difference between competing objectives and mismatched generalization. Which one
    cannot be fixed by more safety data, and why?
16. Why is attack success higher in base64 (0.53) than in English (0.06), even though the model
    is less capable in base64?
17. State {{eq:safety-coverage-lags-capability-by-construction}}. Why does the number of
    uncovered areas level off instead of shrinking?
18. At a 0.3% base rate, what fraction of guardrail alarms are wrong? Work it out step by step.
19. At the threshold that minimises total cost, how many legitimate users are refused for each
    harm prevented?
20. Across a plausible range of cost ratios, the best threshold moves from 0.84 to 0.02. Which
    ratio is it, and where is it written down?
21. A guardrail blocks 0.0% of an attacker who makes thirty attempts. Given that, what does a
    guardrail really buy you?

**Data leakage**

22. Why can a secret that appears only once in training data still be extracted? What happens to
    that risk as models get bigger?
23. Why is a UUID that appears once more extractable than a phone number format that appears
    4,100 times?
24. State {{eq:dedup-helps-the-common-secret-not-the-rare-one}}. What does deduplication (removing
    repeated copies) remove, and what does it leave behind?
25. Memorisation accounts for only 2.9% of leaked records. What are the three largest
    categories?
26. Compute the chance of a cross-tenant hit (one customer getting another's cached answer) for
    a semantic cache shared across 340 tenants.
27. Why does raising the cache's similarity threshold not fix the cross-tenant problem? What
    does fix it?
28. Why does redaction not stop membership inference (an attacker working out whether a record
    was in the data)?

**Tool abuse and sandboxing**

29. Why is an agent a confused deputy, a trusted helper tricked into misusing its own powers,
    even when it is set up correctly?
30. State {{eq:a-sandbox-without-scoped-credentials-moves-nothing}}. Which two capabilities does
    a sandbox not remove, and why?
31. Why is a credential stored in an environment variable not scoped, whatever the policy says?
32. Show that `search + email` does more damage than the sum of its parts. What basic ability
    does the pair provide that neither has alone?
33. How many subsets of size two or more does a 20-tool agent have? How many of them get
    reviewed?
34. Which actions in {{sec:9-practical-example}}'s table are hardest to undo? Why is that the
    opposite of the usual way of ranking them?
35. State {{eq:approval-must-sit-at-the-outcome-not-the-call}}. Why can no rule that checks one
    call at a time capture a combination of calls?

**Poisoning, permissions and governance**

36. Why does the size of a dataset not affect the price of a poisoning attack?
37. Which attack is cheaper, a targeted backdoor or broad degradation? Which one does volume
    detection find?
38. State {{eq:trust-is-a-product-over-the-supply-chain}}. Eight links average 0.931; what is the
    combined trust?
39. What does a signature on model weights prove? What does it not prove?
40. Why does verification level off at a floor, and what sets that floor?
41. Why does the catch rate of an approval queue peak at some middle volume, rather than at the
    lowest or highest?
42. State {{eq:a-low-rejection-rate-trains-approval}}. Why is habituation (reviewers getting
    used to clicking "approve") not a criticism of the reviewers?
43. State {{eq:delegation-preserves-authority-unless-attenuated}}. Why is a chain of authority a
    maximum rather than a minimum?
44. Which audit fields answer "why did it do that" rather than "who did it", and how often are
    they recorded?

## Assignment: a boundary audit

Take an AI system you are responsible for or can inspect. Write an audit with six sections.

**1. The boundary inventory.** List every control your architecture diagram treats as a
boundary. For each one, say whether an attacker who can retry defeats it, using
{{eq:detection-layers-fail-against-an-adaptive-attacker}}. Mark every row where the diagram shows
a boundary but your analysis shows only a cost-raiser.

**2. The four counts.** Compute these four numbers for your own system:

- the share of a typical context that is untrusted;
- the number of paths from an untrusted source to a privileged sink (sources × sinks);
- your excess authority ratio, weighted by damage;
- your combined supply-chain trust.

Each one takes about an afternoon. Say which of the four you already knew.

**3. The subtraction list.** {{part:26}}'s through-lines named five cheap subtractions: trim the
prompt, key the cache by tenant, redact at emit, filter before ranking, and remove a tool. For
each one, decide whether it applies to you, price it in days, and estimate what risk it removes.
Then rank them against whatever detection work is on your roadmap now.

**4. The queue.** Measure your approval queue's volume, rejection rate and time per item. Compute
$K(v)$, the catch rate at volume v, and find where it peaks. Then plant an item that should be
rejected, and see whether it is caught.

**5. The chain.** Follow one request through every hop. At each hop, record the authority it
holds and whether the principal chain header (the record of who the request is really acting
for) survives. Then audit a past incident against {{sec:9-practical-example}}'s six fields, and
count the questions you could not answer.

**6. What you could not measure.** List every quantity this audit needed that you could not get.
As in the audits for {{part:22}} through {{part:25}}, this is the most valuable section. Here it
will usually be dominated by two unknowns: the attacker's attempt budget, and the cost ratio of
harm to refusal.

Length: eight to twelve pages and a spreadsheet.

## Challenge problems

**A. The attempt budget.** Every detection-versus-capability result in this part depends on how
many attempts an attacker gets. {{cite:zou2023universal}}'s transfer result means you cannot see
that number in your own logs, because the attacker can practise elsewhere. Design a way to
estimate it, using transfer measurements, public collections of attacks, or honeypot data (decoy
systems set up to attract attackers). Then compute where your controls really end up under your
estimate.

**B. Correlated layers.** {{ch:sec-threat-model}} multiplies the miss rates of detection layers,
and {{ch:sec-poisoning}} multiplies the trust of supply-chain links. Both assume the parts fail
independently. Model realistic correlation in each case, and work out how much of each chapter's
conclusion survives. Does any recommendation reverse?

**C. The reachable subset graph.** {{ch:sec-tool-abuse}} counts $2^n$ tool subsets and notes that
most of them can never actually happen. Build the graph of reachable combinations from real
execution traces, price the most dangerous ones, and work out how much of the exponential growth
is real.

**D. Typed attenuation.** *Attenuation* means reducing authority as a request passes from hop to
hop. {{ch:sec-permissions}} models it as uniform scaling, and {{sec:15-advanced-concepts}} argues
that typed attenuation, which removes whole capabilities, is strictly better. Design a typed
attenuation scheme for a mixed set of tools, including how each hop knows what to remove. Price
it against per-user delegation.

**E. The cost ratio.** Three chapters in this part end at a cost ratio nobody states: harm
against refusal, exposure against hit rate, and damage against usefulness. Design a process
that draws one of them out, from incident history or from the choices people actually make. Run
it. Report what your current threshold implies about the ratio your organisation is acting as
if it believes.

**F. The whole-part residual.** Combine four models into one figure for the risk left over in a
specific system: {{ch:sec-threat-model}}'s capability model, {{ch:sec-tool-abuse}}'s damage from
combinations, {{ch:sec-poisoning}}'s chain trust, and {{ch:sec-permissions}}'s approval catch
rate. Which term dominates? Does the ranking of fixes change when you optimise them together
rather than one at a time?

## Interview preparation

Rehearse these until your answer is a structure you can rebuild, not a line you memorised. Each
item gives a claim you might hear, then the order in which to answer it.

1. "We have delimiters and an ignore-instructions line." — Point out that this is just a string
   the attacker also reads, then give the 8% figure.
2. "Our injection classifier blocks 94% of known attacks." — A fixed test set against an attacker
   who adapts, then where the success rate ends up.
3. "We sandbox the agent." — Ask which axis the sandbox limits, then name the two rows a sandbox
   does not touch.
4. "We rate-limit, so injection is handled." — The indirect channel (attacks hidden in content),
   then transferability.
5. "The corpus has four hundred million items." — Cost is per fraction, then the $6,000.
6. "We verify all model signatures." — Identity versus behaviour, then the unsignable floor.
7. "Our guardrail has a 91% true-positive rate." — Base rate, then precision, then refusals per
   prevented harm.
8. "Search and email are both approved." — Composition, then the sum of parts.
9. "We approve every tool call." — Seconds per item, then rejection density, then $K(v)$.
10. "Our audit log records who called the API." — It answers only 11% of questions, then the
    principal chain.
11. "We deleted the malicious document." — Derived stores (indexes, caches and copies built from
    it), then the fan-out.
12. "Our semantic cache saves 30% of calls." — How many tenants share it, then 433 to one.

Items 5 to 9 follow the same pattern. For item 5, the point is that poisoning cost depends on the
share of the data you must poison, not the dataset's size. For item 6, a signature proves who
made a file, not how it behaves. For item 7, a rare harm makes most alarms false. For item 8, two
safe tools can be dangerous together. For item 9, reviewers who see too many items stop really
checking them.

The pattern across all twelve: **name what the control limits, ask whether the attacker can
retry, and price the subtraction that would remove the reach instead.** That is the whole part
in one sentence, and it is the question worth having ready.
