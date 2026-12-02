---
id: fm-architecture
status: final
---

## The shape of the book

The book has twenty-eight parts, 240 chapters, fifteen projects, a six-chapter
capstone (a final project that ties everything together), and fifteen
appendices. The order of the parts is not random. It is also not just a way of
sorting topics into groups. It is a dependency order. Each part is placed at the
earliest point where you have already met every idea it needs.

In plain words: you never have to use an idea before the book has taught it.

A program checks this rule automatically. Every chapter lists the ideas it
`requires` (needs you to know already) and the ideas it `provides` (teaches
you). The build fails if a chapter depends on an idea that only appears later.
The diagrams below show that same dependency structure in a form people can
read.

## Part dependency graph

In the diagram below, a solid arrow means a hard prerequisite. You cannot read
the part at the arrow's head without first reading the part at its tail. A
dashed arrow means a soft prerequisite. The part at the head is clearer if you
have read the tail first, but it still makes sense on its own.

```mermaid {#fig:part-graph caption="Hard and soft dependencies between the twenty-eight parts. Reading order is a topological sort of this graph; the numbered sequence in the table of contents is one such sort."}
graph TD
  I[I · Mathematics] --> IV[IV · Classical ML]
  I --> VI[VI · Deep Learning]
  II[II · Python] --> III[III · Data Science]
  II --> IV
  III --> IV
  IV --> V[V · ML Engineering]
  IV --> VI
  V -.-> XXIV[XXIV · MLOps / LLMOps]
  VI --> VII[VII · Transformers]
  VI --> XIII[XIII · Multimodal]
  VII --> VIII[VIII · NLP]
  VII --> IX[IX · Foundation Models]
  VII --> XIII
  VIII --> XI[XI · Embeddings]
  IX --> X[X · LLMs]
  X --> XII[XII · RAG]
  X --> XIV[XIV · Fine-Tuning]
  X --> XV[XV · Quantization]
  X --> XVI[XVI · Reasoning]
  X --> XVII[XVII · Agents]
  XI --> XII
  XII --> XVIII[XVIII · Agentic Systems]
  XIII --> XII
  XVI --> XVII
  XVII --> XVIII
  XVII --> XIX[XIX · MCP]
  XVIII --> XX[XX · AI for Data Science]
  XVIII --> XXI[XXI · AI Coding]
  XIX --> XVIII
  XII --> XXII[XXII · System Design]
  XVIII --> XXII
  XV --> XXIII[XXIII · Serving & Infra]
  XXII --> XXIII
  XXII --> XXIV
  XXIII --> XXIV
  XXIV --> XXV[XXV · Evaluation]
  XVII --> XXVI[XXVI · Security]
  XXV --> XXVI
  XXVI --> XXVII[XXVII · Responsible AI]
  XXV -.-> XXVIII[XXVIII · Research]
  XXVII -.-> XXVIII
  IX -.-> XXVIII
```

Three features of this graph are worth pointing out. They explain how the book
is built better than the list of parts does.

**Part VII is the articulation point.** An articulation point is a single place
that holds a network together. If you removed Part VII, the graph would split
into two halves with no link between them. Everything before it is the general
theory of how machines learn from data. Everything after it follows from one
particular architecture, the Transformer. This is why the book will not let you
skip it.

**Evaluation comes late but applies throughout.** Evaluation means measuring
whether a system actually works. Part XXV depends on almost everything else.
That is because evaluating a search system, a reasoning model and an agent are
truly different problems, and each needs its own words and methods. Placing it
late has a cost. Parts XII through XXI each have to discuss evaluation on their
own terms before the full treatment arrives. That repetition is on purpose. The
other option would be a careful evaluation part near the start, before you have
built anything to evaluate. That would teach you nothing.

**Security depends on agents, not the reverse.** {{maturity:ESTABLISHED}} A
threat model is a description of how an attacker could harm a system. A system
that only writes text has one kind of threat model. A system that can run tools
(send emails, change files, call other programs) has a very different one. If
the book covered security before Part XVII, where agents and tools are taught,
it could only cover the smaller of the two problems.

## Concept flow through the book

The parts organise the material into chapters. But the ideas themselves travel
through the book in a different way. A small number of ideas appear early. They
then come back again and again, each time in more depth.

```mermaid {#fig:concept-spine caption="The five concept spines. Each is introduced once, then reinterpreted in progressively more demanding settings rather than re-taught."}
graph LR
  subgraph OPT[Optimisation]
    A1[gradient descent<br/>Part I] --> A2[backpropagation<br/>Part VI] --> A3[Adam, schedules<br/>Part VI] --> A4[pretraining at scale<br/>Part IX] --> A5[preference optimisation<br/>Part IX, XIV]
  end
  subgraph REP[Representation]
    B1[vectors, norms<br/>Part I] --> B2[features<br/>Part III] --> B3[learned features<br/>Part VI] --> B4[contextual embeddings<br/>Part VIII] --> B5[retrieval geometry<br/>Part XI] --> B6[multimodal alignment<br/>Part XIII]
  end
  subgraph ATT[Attention]
    C1[dot products<br/>Part I] --> C2[soft alignment<br/>Part VII] --> C3[KV cache<br/>Part VII, X] --> C4[serving economics<br/>Part XXIII]
  end
  subgraph UNC[Uncertainty]
    D1[probability<br/>Part I] --> D2[inference, A/B<br/>Part III] --> D3[calibration<br/>Part IV] --> D4[hallucination<br/>Part X] --> D5[LLM-as-judge<br/>Part XXV]
  end
  subgraph SYS[Systems]
    E1[pipelines<br/>Part V] --> E2[drift<br/>Part V] --> E3[agent state<br/>Part XVII] --> E4[architecture<br/>Part XXII] --> E5[observability<br/>Part XXIV]
  end
```

The diagram shows five of these "spines". Each idea is introduced once. After
that it is not taught again from zero. Instead it is reused in harder and harder
settings.

When a later chapter says an idea is being "revisited", this is what it means.
The definition stays the same. But the setting is harder, and the shortcuts you
were allowed earlier now have to be dealt with properly.

## Recommended learning sequence

The default order is simply the book's own order. Two other routes are worth
describing clearly.

**The complete sequence** takes 24 to 30 months at two chapters a week,
including the projects. You read Parts I through XXVIII in order. You build each
project when it appears, rather than saving it for later. The dependency graph
was designed for this route. It is the only route where you never have to take
anything on trust.

**The practitioner sequence** takes roughly 12 months. It is for someone who
already writes Python for real, working systems. You use Parts I and II as
reference, looking things up when you need them rather than reading straight
through. You skim Part III. You read Parts IV, V and VI properly. The reason is
that the classical material in those parts is where you really learn two key
things: careful evaluation, and the bias-variance trade-off (the balance between
a model that is too simple and one that memorises its training data). Then you
read Parts VII onward in full. This route has a risk. You may end up able to
build a Transformer but unable to read an overfitting curve, the graph that
shows a model memorising instead of learning. That is a real gap, and a common
one.

The table below estimates how long each group of parts takes, at about ten
hours of study per week. Most of the time goes into the projects, and that is
also where most of the learning happens.

{#tbl:sequence caption="Estimated effort by part group, at roughly ten hours per week. Project time is the dominant term and is where most of the learning happens."}

| Parts | Material | Chapters | Reading | Projects | Total |
|---|---|---|---|---|---|
| I–II | Mathematics, Python | 20 | 6 weeks | — | 6 weeks |
| III–V | Data science, classical ML, ML engineering | 28 | 10 weeks | 2 projects, 4 weeks | 14 weeks |
| VI | Deep learning | 13 | 6 weeks | 1 project, 2 weeks | 8 weeks |
| VII–VIII | Transformers, NLP | 17 | 8 weeks | 1 project, 3 weeks | 11 weeks |
| IX–X | Foundation models, LLMs | 20 | 9 weeks | 1 project, 3 weeks | 12 weeks |
| XI–XII | Embeddings, RAG | 19 | 9 weeks | 1 project, 4 weeks | 13 weeks |
| XIII–XV | Multimodal, fine-tuning, quantization | 28 | 12 weeks | 3 projects, 7 weeks | 19 weeks |
| XVI–XIX | Reasoning, agents, agentic systems, MCP | 31 | 14 weeks | 3 projects, 8 weeks | 22 weeks |
| XX–XXIV | Applied AI, system design, infrastructure, ops | 35 | 15 weeks | 2 projects, 6 weeks | 21 weeks |
| XXV–XXVIII | Evaluation, security, responsible AI, research | 29 | 12 weeks | 1 project, 3 weeks | 15 weeks |
| Capstone | Multimodal agentic platform | 6 | 3 weeks | 8 weeks | 11 weeks |

## Difficulty progression

The book does not get steadily harder from start to finish. Pretending it does
would mislead you. You might think you had hit a wall you could never get past,
when really you had just reached Part VI, which is hard for everyone.

```mermaid {#fig:difficulty caption="Relative difficulty by part. The two genuine step changes are backpropagation in Part VI and the shift from single-component reasoning to distributed-system reasoning in Part XXII."}
graph LR
  P1["I–III<br/><b>Foundational</b><br/>slow but not hard"] --> P2["IV–V<br/><b>Moderate</b><br/>many ideas, each small"]
  P2 --> P3["VI<br/><b>First step change</b><br/>backpropagation"]
  P3 --> P4["VII–VIII<br/><b>Hard, then easier</b><br/>attention rewards effort"]
  P4 --> P5["IX–XII<br/><b>Moderate</b><br/>conceptually clear"]
  P5 --> P6["XIII–XVI<br/><b>Uneven</b><br/>breadth, not depth"]
  P6 --> P7["XVII–XIX<br/><b>Moderate</b><br/>design over theory"]
  P7 --> P8["XX–XXIV<br/><b>Second step change</b><br/>systems thinking"]
  P8 --> P9["XXV–XXVII<br/><b>Subtle</b><br/>easy to read, hard to do"]
  P9 --> P10["XXVIII<br/><b>Open</b><br/>no settled answers"]
```

The diagram shows how difficulty rises and falls across the parts. There are two
real jumps: backpropagation in Part VI, and the move to thinking about whole
distributed systems in Part XXII.

> IMPORTANT: Part VI, Chapter 53 is where backpropagation (the method a network
> uses to work out how to improve itself) is derived from scratch. It is the
> single hardest point in the first half of the book. Readers who get stuck
> usually get stuck there. It is also the chapter that makes the next two
> hundred pages feel obvious. Set aside a week for it. Write the code yourself
> before you move on, not after.

The second jump, at Part XXII, catches a different kind of reader. The
mathematics there is not harder. What makes it hard is this: correctness stops
being about one component working on its own. It becomes about a whole system
working while it is under heavy load, while some parts are failing, and while
someone is deliberately feeding it bad input. Readers who are strong in machine
learning but weak in distributed systems (software that runs across many
machines) find this harder than Part VI.

## Technology stack

A technology stack is the set of tools a project is built with. This book keeps
its stack small on purpose. Every tool below was chosen because it is good for
teaching. Each one is introduced only after you have learned the idea it is
built on.

{#tbl:stack caption="The stack, and where each piece first appears. Frameworks are always preceded by a from-scratch implementation of what they abstract."}

| Layer | Tool | First used | Why this one |
|---|---|---|---|
| Language | Python 3.12+ | Part II | Where the ecosystem is |
| Numerics | NumPy | Part II | The array semantics every other library inherits |
| Data | Pandas | Part II | Dataframe semantics, including the sharp edges |
| Classical ML | scikit-learn | Part IV | Consistent API, honest defaults |
| Deep learning | PyTorch | Part VI | Explicit control flow; easiest to read the internals of |
| Models and datasets | Hugging Face Transformers, Datasets | Part VIII | The de facto distribution layer |
| Vector search | Qdrant | Part XI | Payload filtering and hybrid search without extra services |
| Sparse retrieval | BM25 (from scratch, then a library) | Part XI | The baseline dense retrieval must beat |
| APIs | FastAPI | Part XXII | Async-native, typed, generates its own schema |
| Agent orchestration | LangGraph | Part XVIII | Explicit graph state, after building the loop by hand |
| Tool protocol | MCP | Part XIX | The interoperability layer, built from the spec |
| Local inference | llama.cpp, Ollama, MLX | Part XV | Three different answers to the same constraint |
| Serving | vLLM | Part XXIII | Continuous batching and paged attention in the open |
| Containers | Docker, Kubernetes | Part XXIII | What production actually runs on |

Before any framework appears, you first build the thing it does from scratch.
That way you know what the framework is hiding from you.

> NOTE: Software frameworks change faster than a book can be updated. The exact
> versions used are fixed in the repository's requirements file, not in the
> text. The chapters teach the idea and the general shape of each tool's
> interface. So when a new version comes out, you only need to check the
> documentation. You do not need to re-read the chapter.

## Research-paper reading strategy

The book cites research papers because, sooner or later, you will need to read
them yourself, without a book explaining them to you. Reading papers is a skill,
and you can practise it.

**The three-pass method.** You read a paper in up to three passes.

- First pass, five minutes. Read the title, the abstract (the short summary at
  the top), the introduction, the section headings, the figures, and the
  conclusion. You are answering one question: is this paper relevant to me?
- Second pass, an hour. Read the main text, but skip the proofs. Study every
  figure and table. Mark what you do not understand. By the end you should be
  able to explain the paper's main contribution to someone else.
- Third pass, several hours, and only for papers that really matter to you.
  Rebuild the work yourself. Work through the equations again on your own.
  Before you look at the ablation table, predict what it will show. (An
  ablation is an experiment where the authors remove one part of their system
  to see how much that part mattered.)

You have understood a paper when you can say what its authors got wrong or left
unfinished.

**Read in dependency order, not publication order.** Suppose you read the
Transformer paper before the earlier attention papers it was answering. You end
up with a description you can repeat, but not much more. Now suppose you read
Bahdanau, then Luong, then Vaswani, in that order. You understand why each
design choice was made, because you have seen the problem each paper solved.
The annotated bibliography at the back records, for each work, what came before
it and what grew out of it. So you can see these chains for yourself.

**Read the ablations before the headline.** A paper's main result tells you what
the authors want you to believe. The ablation table tells you which parts of
their system actually produce the result. When the two disagree, trust the
ablation table more.

**Distrust single-paper results.** {{maturity:ESTABLISHED}} A result that no
other group has reproduced independently is only a hypothesis, an idea still
waiting to be confirmed. This is not cynicism. It is the very reason this book
uses maturity labels.

The table below suggests how many papers to read in full for each group of
parts. The chapters cover the content of these papers. Reading the originals
builds a separate skill: the skill of reading originals.

{#tbl:paper-schedule caption="Paper-reading load by part group. The book's chapters cover the content; reading the originals develops the skill of reading originals."}

| Parts | Papers to read in full | Emphasis |
|---|---|---|
| I–V | 0–2 | Concentrate on the material; papers come later |
| VI | 4 | Backpropagation, ResNet, Adam, batch normalisation |
| VII–VIII | 6 | The attention lineage, in order, then BERT |
| IX–X | 8 | Scaling laws, instruction tuning, RLHF, DPO |
| XI–XII | 5 | Dense retrieval, RAG, reranking, GraphRAG |
| XIII–XVI | 8 | CLIP, ViT, LoRA, quantization, reasoning |
| XVII–XIX | 5 | ReAct, tool use, the MCP specification |
| XX–XXVIII | 12 | Chosen by the reader's direction |

## Project progression

There are fifteen projects. Each one comes straight after the part that gives
you what you need to build it. And each one is harder than the last in one
specific way.

```mermaid {#fig:projects caption="The fifteen projects and the capstone. Each arrow means the later project reuses code, infrastructure, or evaluation harness from the earlier one."}
graph TD
  P1[1 · Tabular prediction<br/><i>after Part V</i>] --> P2[2 · Data science pipeline<br/><i>after Part V</i>]
  P2 --> P3[3 · Image classifier<br/><i>after Part VI</i>]
  P3 --> P4[4 · Transformer from scratch<br/><i>after Part VII</i>]
  P4 --> P5[5 · Small language model<br/><i>after Part X</i>]
  P5 --> P8[8 · Fine-tuned LLM<br/><i>after Part XIV</i>]
  P5 --> P9[9 · Local inference<br/><i>after Part XV</i>]
  P6[6 · Production RAG<br/><i>after Part XII</i>] --> P7[7 · Document intelligence<br/><i>after Part XIII</i>]
  P6 --> P10[10 · Single agent<br/><i>after Part XVII</i>]
  P10 --> P11[11 · Multi-agent system<br/><i>after Part XVIII</i>]
  P11 --> P12[12 · MCP tool ecosystem<br/><i>after Part XIX</i>]
  P12 --> P13[13 · AI data scientist<br/><i>after Part XX</i>]
  P9 --> P14[14 · Production platform<br/><i>after Part XXIV</i>]
  P13 --> P14
  P7 --> P14
  P14 --> P15[15 · Evaluation harness<br/><i>after Part XXV</i>]
  P15 --> CAP[Capstone · Multimodal agentic<br/>data and knowledge platform]
  P8 --> CAP
```

In the diagram, each arrow means the later project reuses something from the
earlier one: its code, its infrastructure, or its evaluation harness (the setup
used to test it).

Every project spells out the same list of things: requirements, architecture,
dataset, folder structure, implementation, testing, evaluation, deployment,
monitoring, and extensions. They are not exercises with an answer key at the
back. They are real systems, each with acceptance criteria, the conditions it
must meet to count as done.

The capstone is not a fifteenth project. It joins all of the projects together
into one system that is actually deployed and running. It is the point of the
whole book.

## Appendices

The appendices are reference material, for looking things up. Several of them
are not written by hand. They are generated automatically from the same data the
chapters use. These are the glossary, the acronym list, the notation table, and
the annotated bibliography. This is why they cannot contradict the main text:
each definition exists in only one place.

The other appendices are written by hand. They are the formula sheet, the Python
reference, the five architecture-comparison tables, the metrics reference, and
the two checklists. They are most useful if you read them after the matching
parts of the book, not before.
