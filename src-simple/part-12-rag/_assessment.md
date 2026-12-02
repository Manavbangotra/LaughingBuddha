---
id: part-12-assessment
status: final
---

## How to use this

This assessment has four sections.

- The **knowledge check** takes about two hours. It shows you which chapters to
  read again.
- The **assignment** has you build a RAG system from start to finish. As in
  {{part:11}}, what you hand in is the **measurement table and the diagnosis**,
  not the code. The reason is simple. Every design decision in this part is
  settled by a number. Either you measured that number or you did not.
- The **challenge** is open-ended. There is no single right result.
- The **interview** section lists questions to practise answering out loud.

No answers are provided. Every question can be answered from the chapters.

## Knowledge check

**Why RAG, and what it costs**

1. Name the four properties that decide between *parametric* knowledge (stored
   in the model's weights) and *non-parametric* knowledge (stored outside, in
   documents) ({{ch:rag-why}}). Then say which of the four fine-tuning can
   provide.
2. Derive {{eq:rag-ceiling}}. What does it tell you about the best possible RAG
   system over a corpus (a document collection) that does not contain the
   answer? Which probe in {{ch:rag-failures}} tests it?
3. Use {{eq:cost-ratio}}. When does long-context stuffing (pasting everything
   into the prompt) beat retrieval? When does the comparison flip the other way?
   Why is the honest answer a *router* (something that picks the method per
   query) rather than one winner?
4. {{ch:llm-long-context}} showed that the context a model can really use is
   well below the context its makers advertise. Explain why that turns the
   RAG-versus-long-context argument from a question of *capability* into a
   question of *selection*. Then explain why explicit selection can be audited
   (checked afterwards) while implicit selection cannot.

**Ingestion and chunking**

5. Define the ingestion loss rate ({{eq:ingestion-loss}}). Then explain why
   {{eq:true-recall}} means a recall score computed over the index overstates how
   good the system is. What is the fix, and why does nobody apply it?
6. Explain {{eq:chunk-dilution}}. Use it to predict what happens to one relevant
   sentence buried in a 2,000-token chunk.
7. {{ch:rag-chunking}} measured the best chunk size for fact-lookup queries and
   for synthesis queries (questions that combine many facts). The two were far
   apart. What does that mean for every published "use 512 tokens"
   recommendation?
8. Derive {{eq:overlap-return}}. What limits how much overlap between chunks can
   help? What does overlap cost you in index size?
9. State {{eq:span-containment}}. Describe the measurement that sets your window
   size. What exactly do you count, and over what sample?

**Indexing, generation, and citation**

10. Explain {{eq:no-order-in-embedding}}. Give two different consequences of it:
    one in {{ch:rag-indexing}} and one in {{ch:rag-structured}}.
11. Post-filtering by permission means you retrieve first and remove the
    documents a user may not see afterwards. Why is this a security problem and
    not only a recall problem? Contrast {{eq:prefilter-permissions}} and
    {{eq:postfilter-permissions}}.
12. State {{eq:deletion-asymmetry}}. Explain why a deleted document is harder to
    remove from a RAG system than it was to add.
13. Derive {{eq:marginal-chunk-value}}. Explain why the extra value of the
    $k$-th chunk eventually becomes negative, so that adding it makes answers
    worse.
14. Use {{eq:u-shape-ordering}}. Where should the best chunk go in the prompt,
    and why is "sorted by score" the wrong order to assemble chunks in?
15. Explain the claim that **an unverified citation is decoration**. What does
    {{eq:post-verification-rate}} measure? Why is the verification cheap compared
    with what it catches?

**Query understanding and advanced retrieval**

16. State the *asymmetry* argument: a user's short question looks very different
    from the document that answers it, so it is a poor search key
    ({{eq:asymmetric-score}}). Say what dual encoders (separate encoders for
    questions and documents) fix, and what they do not
    ({{eq:asymmetry-coverage}}).
17. HyDE has a model write a made-up answer document and searches with that.
    Explain why HyDE works even when the made-up document is factually wrong.
    Then, from {{ch:rag-query-understanding}}'s measurement, name the situation
    in which that stops being true.
18. State {{eq:flat-coupling}}. Explain in one sentence why
    {{ch:rag-chunking}}'s dilemma was never really a fact about retrieval.
19. Prove {{eq:pc-dominance}}. Give the condition under which parent–child
    chunking and flat chunking are equivalent.
20. {{ch:rag-advanced-retrieval}} found that flat $L=12$ beat every parent–child
    setup on the widest queries. Explain the coupling that {{eq:pc-dominance}}
    does not model, and what it argues for.
21. Derive {{eq:augmentation-condition}}. Which chunks does contextual
    augmentation (adding a short note about the surrounding document to each
    chunk) help, and which does it hurt? What does
    {{eq:context-length-constraint}} recommend as a result?

**Graphs, correction, and loops**

22. Define a *global question* ({{eq:global-aggregate}}): one whose answer
    depends on the whole corpus. Prove that top-$k$ retrieval cannot answer one.
23. {{ch:rag-graph}} measured similarity top-$k$ scoring *worse than a uniform
    random sample* on global questions. Explain this using {{eq:selection-bias}}
    and {{eq:bias-floor}}. Say what shape each error curve has.
24. Community summaries levelled off at 0.958 coverage, whatever the budget.
    Name the equation responsible. Say what a model that assumed summaries lose
    nothing would have reported instead.
25. Derive {{eq:degree-crossover}}. Compute $d^{*}$ at $k = 50$, $p_e = 0.9$.
    Name the two quantities you would measure in your own corpus to apply it.
26. State {{eq:path-reliability}} and {{eq:max-usable-depth}}. How much does a
    ten-point improvement in extraction accuracy change how many hops you can
    usefully follow in the graph? Why is that number almost never reported?
27. Explain why a standard RAG pipeline has **no error condition**: no way to
    say "I found nothing". What fraction of its output was confidently wrong in
    {{ch:rag-corrective}}'s measurement?
28. Define a *terminal* handler and a *recoverable* handler
    ({{eq:terminal-handler}}, {{eq:recoverable-handler}}). A terminal handler's
    decision is final; a recoverable one's can be undone. State how much each
    one's results got worse under a noisy grader, and the design rule that
    follows.
29. Why does abstention (refusing to answer) never raise accuracy? Answer using
    {{eq:retrieval-risk-coverage}}. Say which reporting mistake this most often
    leads to.
30. Derive {{eq:breakeven-solved}}. Explain why the difficulty of routing and the
    value of routing move in opposite directions. What should the first thing you
    build in an adaptive-RAG project therefore be?
31. State {{eq:loop-degenerates}}. When is an agentic loop exactly the same as a
    fixed chain of steps? Which part of {{ch:rag-corrective}} removes that
    condition?
32. Derive {{eq:quadratic-context}}. Compute the cost ratio of a 12-step query
    to a 1-step query at $B_0 = 900$, $c = 1100$.
33. Explain {{eq:adverse-selection}}. Why did dead-end queries use 53% of the
    token budget while being only 15% of traffic?
34. Why is "the model says it is done" a bad rule for stopping? Answer using
    {{eq:felt-versus-real}}, and name the signal that should replace it.

**Structured data and diagnosis**

35. Prove {{eq:aggregate-unreachable}}. Explain why {{ch:rag-graph}}'s way out,
    community summaries, is not available here ({{eq:aggregate-combinatorics}}).
36. State {{eq:text-to-sql-factored}} and {{eq:schema-recall-hard-ceiling}}. Why
    does a bigger schema budget eventually lower end-to-end accuracy? What does
    {{eq:schema-scaling}} predict about benchmark results at large scale?
37. Explain {{eq:execution-observability}}. What does running a generated query
    tell you, and what does it not? Why is "the query ran without error" not an
    accuracy measure?
38. Derive {{eq:marginal-stage-value}}. Use it to explain why "we tried a better
    embedding model and nothing changed" is usually not evidence about the
    embedding model.
39. Show that the separate oracle headrooms do not add up to the whole gap
    ({{eq:headroom-shortfall}}). An *oracle headroom* is how much a stage would
    gain if you made it perfect. State which way the error leans
    ({{eq:underrating-factor}}). Why is there no reason to use the biased
    method?
40. State {{eq:symptom-collapse}}. Explain why triage based on symptoms will
    never name two of the four stages, whatever the system's real fault is.

## Practical assignment: a RAG system and its diagnosis

Build a complete RAG pipeline over a corpus of at least 5,000 **real** documents
that you did not generate yourself. Good sources are a documentation site, a
policy archive, a codebase, a mailbox, or a set of PDFs. It must include PDFs or
scans. The failures in {{ch:rag-ingestion}} do not happen in clean text, and they
are exactly where real systems break.

**Required components.**

1. **An ingestion pipeline that reports its loss rate.** Take a sample of
   documents and check them round trip: compare the source with what ended up in
   the index. Measure what fraction of the source content reaches the index
   ({{eq:ingestion-loss}}). Report table structure separately from ordinary
   prose. **Keep the parsed text store.** {{ch:rag-failures}} shows that the
   whole diagnosis depends on it.
2. **A chunking sweep** over at least four chunk sizes. Evaluate it on *two
   named query types*, separately ({{ch:rag-chunking}}). Report the best size for
   each type and the compromise size. Also measure your corpus's **orphan-chunk
   rate** (the share of chunks that make no sense on their own) by reading fifty
   chunks by hand.
3. **A parent–child or sentence-window index.** Compare it against your best flat
   setup **at an equal context budget**, meaning the same amount of text sent to
   the model ({{eq:parent-child-budget}}). Do this on both query types.
4. **Prompt assembly with position control.** Measure answer accuracy against
   where the gold chunk (the one that truly holds the answer) sits in the prompt
   ({{eq:u-shape-ordering}}). Add **citation verification** and report
   {{eq:post-verification-rate}}.
5. **A retrieval grader** with its own error rate. Measure it against a hundred
   hand-labelled (query, retrieved-set) pairs. Having a grader is not enough; you
   must know how often it is wrong. Add a retry path that is truly independent
   ({{eq:retry-independence}}). Put an abstention threshold *after* it.
6. **The distraction penalty $\delta$** for your system. Run the same evaluation
   twice: once with retrieval forced on and once forced off. Compare the two on
   the questions the model answers correctly *without* retrieval. Then measure
   the **query mix**: take two hundred real queries and label whether each one
   needed the corpus at all.
7. **The diagnostic ladder** of {{ch:rag-failures}}. Measure prefix-substitution
   headroom for each stage ({{eq:prefix-decomposition}}). Wire up the four probes
   as a "diagnose this query" command that runs in under a minute.

**Required evaluation set.** Write two to three hundred question–answer pairs
yourself from the corpus. Include four named slices:

- a **fact-lookup slice**;
- a **synthesis slice**;
- a **multi-hop slice** (questions that need several linked facts);
- an **unanswerable slice**, at the rate such questions really occur in
  production. This is the one everyone leaves out.

Build this set first.

**You hand in two things.**

- A table with one row per configuration. Its columns are retrieval quality,
  answer accuracy, harm rate, coverage, latency, and cost. Never merge retrieval
  quality and generation quality into one number.
- A **one-page diagnosis**. Say which stage is losing your queries, what the
  prefix decomposition says fixing it is worth, and what you would do next.

Anyone can assemble a RAG pipeline. This part is about knowing which stage to
fix.

## Advanced challenge

Pick one.

**Measure your ingestion loss and act on it.** Find the loss rate for each
document type ({{eq:ingestion-loss}}). Then take the worst type and fix it in
three ways: a better parser, a table-aware extractor, and page-image retrieval
(searching pictures of the pages directly, {{cite:faysse2025colpali}}). Compare
the three on end-to-end accuracy per unit of cost. Report how much of your
system's room for improvement was in a stage that no retrieval metric was
measuring.

**Build the corrective loop and prove the ordering.** Build retrieval grading,
an independent retry, and abstention. Then make the grader worse on purpose by
adding noise to its output. Reproduce {{ch:rag-corrective}}'s asymmetry on your
own system: measure how much accuracy each handler loses for each unit of grader
noise. Report whether the gap between terminal and recoverable handlers survives
real grader errors, which tend to be correlated rather than random. Say by how
much the gap shrinks.

**Decide the graph question with numbers.** Measure your corpus's entity degree
distribution (how many connections each named thing has). Measure your
extractor's edge recall on fifty hand-labelled chunks. Use
{{eq:degree-crossover}} to predict whether a graph index would beat your current
retrieval. Use {{eq:graph-build-cost}} plus {{eq:community-instability}} to price
building and maintaining it. Then run the cheap baselines it must beat: a
RAPTOR-style summary tree and a large random sample. Write a one-page
recommendation. **A well-argued "no" is a complete answer to this challenge.**

**Localise, fix, and re-measure.** Run the full prefix-substitution ladder. Fix
the stage at the top. Then run the ladder again. Report how much the *other*
stages' headroom moved as a result, and whether their ranking changed. This tests
{{ch:rag-failures}}'s central claim on a real system.

## Interview preparation

**"Walk me through a RAG pipeline."** Weak answers list five boxes. Strong
answers name how each stage fails and say which failure is most likely in
production. They also mention ingestion, which the list of boxes never does.

**"What chunk size should we use?"** This is the wrong question. The answer
depends on the mix of queries. The two common query types have best sizes that
are far apart. The better move is to separate the retrieval unit from the
generation unit, so the question stops mattering.

**"Doesn't long context make RAG obsolete?"** Make a cost argument, not a
capability one. Add the point that the context a model can really use is well
below what is advertised. The answer is a router, and where it sends queries
changes as token prices change.

**"Our answers are wrong. What do you check?"** Answer with the ladder, in order.
Start with *is the correct answer in the corpus at all?* Candidates who start
with the prompt have debugged a demo, not a real system.

**"Our retrieval recall@10 is 0.94 and users are unhappy."** Ask: recall against
what, the index or the corpus? Ingestion loss makes recall measured on the index
look better than it really is. Then look at generation: did the model actually
use the retrieved text?

**"How do you know the model used what you retrieved?"** Check each citation
against the retrieved passages, rather than trusting the model's word. An
unverified citation is decoration.

**"When would you use GraphRAG?"** When entity degree is high enough that the
retrieval slots get diluted, and extraction accuracy is high enough that a
traversal survives several hops. Give the two numbers you would measure. A
strong answer also names the cheaper baselines and says they usually win.

**"Should we make it agentic?"** Only if you cannot predict from the question
how many steps it will need. Then: build the grader first. A loop you cannot
observe is just a chain with a bigger bill, and its cost grows with the square
of the number of steps.

**"What does your system do when retrieval fails?"** If the answer is "it
generates anyway", that is your finding. Then: grade, retry independently,
abstain last, and stop when progress stops rather than when the model says it
is done.

**"Can we point it at our data warehouse?"** Not by embedding the rows: no
top-$k$ contains a `SUM`. Use text-to-SQL instead. Then the real problem is
schema retrieval, finding the right tables and columns. That is where the
benchmark numbers actually collapse.

**"How would you evaluate this?"** Measure retrieval quality and generation
quality separately, always. Then split by query type. Include an unanswerable
slice. Compare at equal context budgets. And rebuild the evaluation set from
real production traffic, because testing only offline is not real testing.
