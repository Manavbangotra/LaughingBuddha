---
id: part-01-intro
status: final
---

## What this part is for

Machine learning is applied mathematics. That does not mean you must be a
mathematician to do it. It means something more practical. Many design choices
you will meet later in this book are really facts of mathematics dressed up as
engineering. Why does attention divide by a square root? Why do learning rates
need schedules, that is, plans for changing them over time? Why are PCA and LoRA
secretly the same idea? Why does your A/B test need more traffic than you
expected? Each answer is a piece of maths wearing engineering clothes.

You can build systems without knowing this. Many people do. But without it you
cannot *predict* how those systems will behave. You cannot work out what went
wrong when they fail. And you cannot read the research papers that explain why
anyone chose these designs in the first place. This part exists so that the rest
of the book can explain things to you honestly, instead of asking you to just
accept them.

In plain words: you can drive a car without knowing how the engine works, but
you cannot fix it.

## What is here, and what is deliberately not

There are twelve chapters. They cover the mathematics this book actually uses:

- **Chapters 1–2** — notation and functions. You learn how to read mathematical
  writing without getting stuck on the symbols. You also meet the small family
  of functions that keep coming back: exponentials, logarithms, and the
  S-shaped logistic curve.
- **Chapters 3–6** — linear algebra, the maths of lists and grids of numbers.
  You cover vectors and dot products, matrices as transformations, norms and
  distances, and decompositions (ways of breaking a matrix into simpler parts).
  Every model in this book is written in this language.
- **Chapters 7–10** — probability and statistics. You cover uncertainty,
  distributions, how variables relate to each other, and how to reach a
  conclusion you can defend from a limited sample of data.
- **Chapters 11–12** — calculus and optimisation. You cover derivatives and
  gradients, then gradient descent. Gradient descent is how every model in this
  book is trained.

What is left out matters just as much. There are no determinants beyond a
one-line mention. There is no Cramer's rule, no cofactor expansion, no
measure-theoretic foundations (the very formal basis of probability theory), and
no matrix inversion by hand. University courses always teach these, but this
book never uses them again. A maths course has to be complete. A book like this
one has to be *selective*. To choose, we asked one question about every topic:
does anything from Part VII through Part XXVIII need it? If not, it is out.

Two topics get more space than a normal course gives them, for the same reason.
The first is the **singular value decomposition** (Chapter 6), a way of
splitting any matrix into simple pieces. It is built up properly, because
low-rank structure (the idea that a big table of numbers often hides a much
simpler pattern) links together PCA, embeddings, LoRA, and the rank limit inside
multi-head attention. The second is the **variance of a dot product in high
dimension** (Chapter 9). It is treated as a result in its own right, not as a
side exercise. That is because it is the reason attention uses its scaling
factor, and the reason weights start at the sizes they do.

## The order, and why it is not the usual one

The usual order is linear algebra, then calculus, then probability. This part
goes linear algebra, then probability, then calculus. The two calculus chapters
are the hardest here. Putting optimisation last lets it build on everything that
came before. Gradient descent also makes much more sense once you can already
write down an expectation, that is, an average over all the data you might see.

```mermaid {#fig:part1-deps caption="Dependencies within Part I. The three tracks — linear algebra, probability, calculus — are largely independent until Chapter 12 draws all of them together."}
graph LR
  C1[1 · Notation] --> C2[2 · Functions]
  C2 --> C3[3 · Vectors]
  C3 --> C4[4 · Matrices]
  C3 --> C5[5 · Norms]
  C4 --> C6[6 · Eigen & SVD]
  C5 --> C6
  C2 --> C7[7 · Probability]
  C7 --> C8[8 · Random variables]
  C8 --> C9[9 · Covariance]
  C3 --> C9
  C9 --> C10[10 · Inference]
  C2 --> C11[11 · Derivatives]
  C3 --> C11
  C11 --> C12[12 · Optimisation]
  C5 --> C12
  C8 --> C12
```

If you are in a hurry, the shortest honest path to Part VI is Chapters 2, 3, 4,
5, 11 and 12. That is functions, the linear algebra, and the calculus. You will
need Chapters 7 through 10 before Part III, and Chapter 6 before Part IV.

## How these chapters are structured

Part I uses the book's shorter, *focused* chapter template, which has twelve
sections. Parts VI onward use a longer template with twenty-one sections. The
difference is in scope, not in care. Derivations (step-by-step working of
formulas) are still worked out, not just stated. Every idea still gets a number
example small enough to check by hand. And almost every chapter has code you can
run.

Each chapter follows the same pattern on purpose:

1. **Intuition first, then the formal version.** A feeling for an idea that you
   can sharpen later beats a definition you cannot picture.
2. **A number example you can check.** If you cannot test a formula on three
   numbers, you do not understand it yet.
3. **Code that runs.** Every listing marked Tier A in this part was actually
   run. The arithmetic in the text and the arithmetic in the code agree, because
   the build checks both.
4. **A pointer forward.** Each chapter tells you where in the book the idea is
   really used. So nothing here is justified only by "you will need this later".

## If the mathematics is hard

It is normal for this to go slowly. Reading maths is not like reading a story.
You cannot do it at the same speed. A page an hour is a fair pace for material
you have never seen. Rereading is the method, not a sign that you are failing.

Three habits are worth building on purpose:

**Write the shapes down.** Above every symbol in an equation, write its size,
for example "3 numbers" or "a 4 by 2 grid". Most confusion about a formula goes
away once you can see that the sizes fit together and which index is being added
up.

**Try the single-number case.** Set every size to one. If the one-number version
is obvious, the full version is usually the same idea, just repeated along each
direction.

**Work a small example by hand, then check it in code.** Vectors with three
numbers and 2×2 matrices are enough to show up almost any misunderstanding. They
are also small enough that you can find your own arithmetic mistakes.

> IMPORTANT: Do not try to memorise this part. It is a reference as well as a
> course. The notation appendix and formula sheet exist exactly so that you do
> not have to hold it all in your head. What you should aim to keep is the
> *shape* of each idea. What does a dot product measure? What is an eigenvector
> for? What does a p-value say, and what does it not say? You can always look
> up the details. You cannot look up the shapes.

## What you should be able to do at the end

Read an equation in a machine learning paper and know what kind of thing each
symbol stands for. Multiply matrices, and predict the size of the answer before
you work it out. Explain what a dot product measures, and why cosine similarity
divides it by the lengths. Use Bayes' theorem on a real problem and get the
surprising answer right. Say what a p-value means without saying anything false.
Work out a gradient by hand for a small function built from other functions.
Explain why gradient descent works, and the two different ways it can fail.

The knowledge check and assignments at the end of this part test exactly these
skills.
