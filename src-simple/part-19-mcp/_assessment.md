---
id: part-19-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety
minutes. The assignment asks you to **build a server and audit a host**. That is
because most of this part's findings are things a server author or a host
operator can act on directly. The challenge problems are open-ended, with no
single right answer. The interview section lists questions to practise saying out
loud.

No answers are given here. You can answer every question from the chapters.

## Knowledge check

**Why protocols**

1. State the $N \times M$ argument. Then say what is wrong with the usual version
   of it.
2. A small ecosystem loses on build cost. Work out the term that reverses this
   verdict, and say by what year it does so.
3. Explain why people adopt a protocol before it has paid for itself in total
   cost (before it is "break-even").
4. State {{eq:support-window-beats-upgrade-pressure}}. Then explain why a threshold
   parameter can push a probability all the way to its limit (saturate it), while a
   scale parameter cannot.
5. A support window of eight revisions scored $57.8\%$. A window of three revisions
   scored $68.6\%$. What was missing from the larger window?
6. Why should a version number go up only when a change breaks compatibility? What
   does that rule cost you?

**Architecture**

7. Name MCP's participants. Say which one of them the model is not.
8. What changed between the `2025-11-25` and `2026-07-28` revisions? Why is that a
   change to how you run the system, not just a change of style?
9. State {{eq:stateless-removes-the-chain}}. Explain why the gap grows as sessions
   get longer.
10. Your fleet of servers is unevenly loaded under sticky routing, and you add
    replicas (more copies of the server). Predict what happens and explain why.
11. Two deployments both report $99.6\%$ availability. What one extra number tells
    them apart? What are its values here?
12. Explain why a capacity plan driven by availability gives you too little
    replication.
13. Why must `server/discover` be implemented, even though clients do not have to
    call it?

**Primitives**

14. State {{eq:primitive-is-a-controller-choice}}. Give the practical test you use
    to decide which primitive a capability should be.
15. Why is a wrong tool call worse than a failed one? What is the cheapest fix?
16. Demand for your context is highly concentrated: most tasks need the same few
    items. Should you preload more or less? Work it out.
17. Your selection reliability is $55\%$. What does that mean for the fraction you
    should preload?
18. State {{eq:resources-go-stale}}. Compute the volatility threshold — the rate of
    change above which nothing else matters.
19. Why does the freshness threshold fall over time, even when nothing in your
    system changes?

**Schemas and budgets**

20. {{ch:ag-tool-calling}} found that adding tools was nearly free. Square that with
    an inventory of two thousand tools scoring $0.1\%$.
21. Compute the token rent — the context space used up every turn — of an
    inventory of a hundred tools with descriptions of typical length.
22. The inventory has two thousand tools. Why is showing eight better than showing
    sixty-four?
23. At what inventory size does retrieval start to win? Why is that earlier than
    most people would guess?
24. Name the three things that compete for a context budget. Say which one takes
    its share without anyone deciding to give it.
25. Success peaked near $24{,}000$ tokens. Explain the shape of the curve. Say what
    happens to the best split as the budget grows.

**Security**

26. State the three token requirements the specification makes. Name the one
    structural claim that they all boil down to.
27. Derive {{eq:passthrough-is-quadratic}}. Explain why the specification says
    MUST (a hard rule) rather than SHOULD (a recommendation).
28. You have implemented audience binding. What still has no upper limit, and what
    fixes it?
29. Rank the defences against tool poisoning by their measured effect. Justify the
    order.
30. Why can you see and control parameters less well inside an agent than inside
    an ordinary application?
31. State {{eq:approval-is-a-snapshot}}. Give the cheapest way to reduce the risk.
32. Why do stdio implementations (servers that talk through standard input and
    output on the same machine) not use the authorization specification?

**Building and production**

33. What state does an MCP server keep between requests? What does that remove
    from the implementation?
34. Give three things a server author controls that no client can recover later.
35. What is wrong with replacing the whole scope set when answering a step-up
    challenge?
36. State {{eq:review-does-not-scale}}. Give its limit as the number of
    submissions grows.
37. A registry blocks fourteen good servers for every bad one. What decides whether
    that is a good policy?
38. State {{eq:marginal-server-turns-negative}}. Say in words what is true at the
    optimum.
39. Why does a retrieval layer change how many servers you should connect, rather
    than just making a large inventory work better?
40. Explain how governing a registry is connected to what a host can do.

## Assignment: build a server, audit a host

**Part 1: build.** Implement an MCP server for a system you have access to. Write
it directly against the wire format, not with an SDK. It must implement
`server/discover`. It must do version negotiation on every request, with a window
of at least two revisions. It must return an `UnsupportedProtocolVersionError`
that lists the supported versions. It must also implement the tool and resource
families.

**Part 2: make the errors earn their keep.** Every failure path must do three
things: name the field, say what was wrong, and list what would be valid. Then
measure it. Send deliberately broken calls and record how often the client
recovers. Compare that with a baseline whose errors say nothing useful. Report
both numbers.

**Part 3: publish the audit.** Mark every tool with `readOnlyHint` and
`idempotentHint`. Base each mark on what the tool really does, not on what you
claim it does. (A tool is *idempotent* if running it twice has the same effect as
running it once.) Make every write tool take an idempotency key, and record the
key before the tool has its effect. Prove with a test that a replayed call is
suppressed.

**Part 4: cost it.** Report how many tokens your `tools/list` response uses. Then
rewrite the descriptions to the distinguish-only standard — say just enough to tell
each tool apart — and report the count again.

**Part 5: audit a host.** Pick a host you run or can inspect. Count its connected
servers, the total tokens of their schemas, and the share of context those tokens
use. For every token the host holds, record which server it is bound to and which
scopes it carries. Find any server that would accept a token issued for a
different server.

**Part 6: compute the optimum.** Estimate $\sigma$ by ablating servers — removing
them one at a time — over a sample of tasks. Compute the marginal coverage of each
connected server: the share of tasks only it makes possible. Find any server whose
marginal coverage is under one percent.

**Part 7: the recommendation.** Say which servers should be disconnected, which
tokens should get new scopes, and whether a retrieval layer is worth adding.
Back each choice with a number.

Deliverable: working code, plus six pages, with the ablation curve as figure one.

## Challenge problems

**A. Error-quality conformance.** Design and build a conformance suite — a set of
automatic tests — that scores how informative errors are, not just whether errors
exist. Does the message name the field? Does it state the rule that was broken?
Does it list the alternatives? Run it against several public MCP servers and
report the spread of scores. This is the cheapest way to improve reliability that
nobody in the ecosystem has taken yet.

**B. Schema compression.** Design a compact wire format for tool schemas. It
should share type definitions between tools and expand them only for the tools
retrieval picks. On a realistic inventory, measure how much the token rent drops
and how selection accuracy changes.

**C. Volatility-aware resources.** Extend a server so it publishes how often each
resource changes. Extend a host so it applies the threshold from
{{eq:resources-go-stale}} automatically. Compare this against a fixed preload
policy, on content where some items change often and some rarely.

**D. Attested definitions.** Implement signed tool definitions that are pinned
(fixed) at the moment of approval. Design an update path so real changes are still
possible without reopening the rug-pull gap — the risk that a server changes its
tools after you approved them. Where does the trust really rest?

**E. Reputation-weighted admission.** Combine a structural filter with a
reputation signal drawn from how servers are actually used. Test whether the mix
achieves two things at once: it keeps working as the ecosystem grows
(scale-invariance), and it catches the rare cases (tail coverage). Specify which
behaviour signal you need and who could collect it.

**F. Measure the parameters.** Four parameters govern every result in this part:
$\pi$ (poisoned fraction, the share of servers that are malicious), $\lambda$
(hostile-turn rate, how often a turn carries an attack), $\sigma$ (coverage scale)
and $\delta$ (dilution coefficient). None of them has a published estimate.
Measure any one of them for a real ecosystem or model, and publish your method.

## Interview preparation

Practise until you explain the mechanism before you name the technique.

1. Make the case for a tool protocol to someone who has three integrations.
2. Why do protocols spread before they pay for themselves?
3. Your ecosystem's connectivity is $40\%$. What levers can you pull?
4. Why did MCP move from sessions to self-contained requests?
5. You add replicas and the imbalance gets worse. Explain.
6. Two deployments report the same availability. What do you ask next?
7. When is a tool the wrong primitive?
8. Your agent gives confidently wrong answers. All context is preloaded and no
   errors are logged. What do you check?
9. Tool count is nearly free. So why is your two-thousand-tool host unusable?
10. Would you show eight tools or sixty-four?
11. You moved to a context window eight times larger and quality fell. What
    happened?
12. Why does the specification forbid token passthrough, rather than just
    discourage it?
13. You have implemented audience binding. What still has no upper limit?
14. Rank the defences against tool poisoning.
15. A server was approved six months ago. What have you assumed?
16. What are the three things a server author can do that matter most?
17. Why can't a registry hire enough reviewers to clear its backlog?
18. How many servers should a host connect, and how would you find out?
