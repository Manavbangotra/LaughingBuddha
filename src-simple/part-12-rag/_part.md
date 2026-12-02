---
id: part-12-intro
status: final
---

## What this part is for

{{part:11}} stopped at *a ranked list of documents*: you asked a question and got
back the documents most likely to hold the answer, best first. This part is about
what happens next. It is also where two halves of the book that were kept apart
until now finally meet. One half is {{part:10}}, on how a language model
*generates* text. The other is {{part:11}}, on the machinery for *retrieving*
documents. Put them together and you get *RAG*, short for *retrieval-augmented
generation*: you fetch relevant documents first, then let the model write its
answer using them.

**The danger in this part is different from the danger in every earlier part.**
In Parts IX and X, the problem was sources that nobody had checked properly. In
{{part:11}}, the problem was an excellent body of research that people in
practice ignore. RAG has a different problem. **The research is almost entirely
about the interesting five percent, and the failures are almost entirely in the
boring ninety-five.** In plain words: researchers write about the clever bits,
but real systems break on the dull bits. There are hundreds of papers on ways to
retrieve documents. There are roughly none on pulling tables out of PDF files.
Yet more real, deployed RAG systems (*production* systems, the ones actual users
rely on) fail on PDF tables than on anything the papers discuss.

> **The rule adopted for this part: when the literature's attention and the
> failure mass are in different places, say so and follow the failure mass.**

In plain words: if the papers look one way and the breakages happen somewhere
else, we tell you so, and we spend our time where things break.

In practice, that means four things. {{ch:rag-ingestion}} and {{ch:rag-chunking}}
get full weight, even though there is almost no research to cite for them.
{{ch:rag-graph}} gets a careful count of its costs, not a sales pitch. And
{{ch:rag-failures}} is where the whole part ends up. It is the chapter with the
least new material and the most practical value for running a real system.

## The organising idea

**RAG is not a technique. It is a decision about where knowledge lives, and every
chapter is a consequence of having moved it out of the weights.**

Here is what that means. A normal language model stores what it knows inside its
*weights*, the millions or billions of numbers it learned during training. RAG
moves knowledge out of the weights and into an outside collection of documents.
Every chapter in this part deals with something that follows from that one move.

Once knowledge lives outside the model, four problems appear that did not exist
before. They map onto the chapters of this part like this:

```text
   THE MOVE                    WHAT IT CREATES              WHAT IT COSTS
   ───────────────────         ───────────────────────      ────────────────
   106 why knowledge left      107 getting documents in     117 an entirely
       the weights             108 cutting them up              new failure
                               109 finding them again           surface, and
                               110 putting them in a            no single
                                   prompt, with citations       place to look

   WHEN THE BASIC LOOP FAILS
   ─────────────────────────────────────────────
   111 the query was wrong          113 the answer isn't in any chunk
   112 the chunk was wrong          114 retrieval itself was wrong
                                    115 one retrieval was never enough
                                    116 the knowledge isn't text
```

One idea runs through the whole part. It is stated in {{ch:rag-why}} and comes
back in {{ch:rag-failures}}: **every RAG failure is a failure of one of four
stages — the document never made it in, the chunk was wrong, the retrieval
missed, or the generator ignored what it got — and they need completely
different fixes.** Think of a car that will not start. It could be the battery,
the fuel, the starter or the key, and each needs a different repair. Chapter 117
turns this idea into a step-by-step diagnosis procedure. It also measures the
alternative, which is guessing the stage from what a user can *tell* you. Even
the best possible guess of that kind gets the stage right only 51% of the time.
That is barely better than a coin toss. And it never once names two of the four
stages at all.

## Six things worth knowing before you start

**The chunk is doing two jobs, and it should not be.** A *chunk* is a small piece
of a document, cut out so it can be searched and handed to the model. Questions
that look up a single fact work best with one chunk size. Questions that need
the model to combine many facts (*synthesis* questions) work best with a very
different size. {{ch:rag-chunking}} finds that these two best sizes cannot be
reconciled. {{ch:rag-advanced-retrieval}} then shows why the conflict exists at
all. It exists *only* because one object does two jobs: it is both the thing you
search for (the *retrieval unit*) and the thing you send to the model (the
*generation unit*). Separate the two, and the conflict disappears. You no longer
have to trade one need against the other. **This is the highest-value
architectural idea in the part relative to its complexity.** In plain words: it
is cheap to do and pays off a lot. It also keeps coming back. You will see it in
{{ch:rag-graph}}'s community summaries, in {{ch:rag-structured}}'s
row-with-header, and anywhere the thing you search by differs from the thing
you send.

**A citation that is not verified against the retrieved text is decoration.**
{{ch:rag-generation}} argues that citations are a *verification mechanism*, a
way to check the answer, and not just a feature of the user interface. You can
check citations after the answer is written (*post-hoc* checking). The question
is simple: does the text that was cited actually support the claim? This check
is cheap, and it is almost never done. Without it, citations make a wrong answer
look *more* trustworthy, not less. It is like a student who adds footnotes to an
essay without reading the books.

**Retrieval cannot fail loudly.** A similarity search always returns its $k$
nearest neighbours. It returns the closest matches it has, however far away they
really are. So a standard RAG pipeline has **no error condition**: no way to say
"I found nothing useful" ({{ch:rag-corrective}}). Every other part of a real
system has a way to report failure. This one quietly returns the least-bad
rubbish it can find. Then the generator writes a confident paragraph from it.

**Some questions are not retrieval problems at all.** Some questions are about
the whole collection of documents (the *corpus*). An example would be "what are
the main themes across all our reports?". {{ch:rag-graph}} shows that no top-$k$
search can answer such a question, because no small set of chunks holds the
answer. It goes further. For such a question, ranking by similarity is *worse
than picking documents at random*. The reason is that its error is *bias*, not
*variance*. In plain words: random picks are noisy but fair, while similarity
picks are always tilted in the same direction, so their mistake never averages
out. {{ch:rag-structured}} makes the exact version of the same point: no
selection of $k$ rows from a table contains a `SUM`.

**Unreliable steps are affordable exactly when they are observable and
undoable.** {{ch:rag-corrective}} finds that the same *grader* (a model that
judges whether retrieved text is relevant) does less than half the damage when
its mistakes can be recovered from rather than being final. {{ch:rag-agentic}}
finds that making each step *observable*, so you can see what it did, buys more
overall success than making each step more *accurate*. One sentence governs both
chapters, and it governs {{part:17}} as well. In plain words: a step that is
sometimes wrong is fine, as long as you can see the mistake and undo it.

**Almost every recommendation in this part is a measurement you have not taken.**
Ingestion loss rate, orphan-chunk rate, answer-span width, entity degree,
extraction accuracy, grader error rate, the distraction penalty, the query mix,
schema recall. Each of these numbers decides how you should build your system.
Each takes about an afternoon to measure. And the research reports almost none
of them. You will meet each one properly in its own chapter.

## What this part does not cover

Agents as a way of building systems belong to {{part:17}}. This part stops at
*retrieval that loops*, meaning retrieval that can search again based on what it
found, and {{ch:rag-agentic}} says so plainly. Multimodal encoders (models that
turn images, audio and other media into numbers) belong to {{part:13}}.
{{ch:rag-structured}} covers only the retrieval question about them. Large-scale
evaluation tools belong to {{part:25}}. So do the warnings about using a language
model as a judge (*LLM-as-judge*), which also apply to RAG scores that need no
reference answer. ANN indexes (fast *approximate nearest neighbour* search
structures), embedding models and reranking are covered in {{part:11}} and are
not taught again here.

## How the chapters build

{{ch:rag-why}} is the core decision: should knowledge be *parametric* (stored in
the model's weights) or *non-parametric* (stored outside, in documents)?
Everything else follows from that choice. So read it first, even if the material
seems familiar. {{ch:rag-ingestion}} and {{ch:rag-chunking}} are the two chapters
with the least research behind them and the most real-world failures. If you are
fixing a broken system rather than building a new one, the answer is most likely
in one of those two. {{ch:rag-indexing}} is mostly a bridge back to {{part:11}}.
If you read that part, you can skim it.

{{ch:rag-generation}} covers the stage that is most under-written in the field
compared with how much it matters. {{ch:rag-query-understanding}} and
{{ch:rag-advanced-retrieval}} are the two improvements that pay off most for a
system that already works, in that order.

{{ch:rag-graph}}, {{ch:rag-corrective}}, {{ch:rag-agentic}} and
{{ch:rag-structured}} are the four *escalations*: heavier tools you reach for
only when the simpler ones are not enough. Each is written so its cost is easy
to see. Read them to decide whether you need them. Usually the right answer is
that you do not.

{{ch:rag-failures}} is the chapter to come back to. It is a procedure, not a
survey. It depends on all eleven chapters before it. And it is the only one that
will still be useful after today's techniques have been replaced by new ones.
