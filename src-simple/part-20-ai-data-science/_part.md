---
id: part-20-intro
status: final
---

## What this part is for

{{part:19}} was about where tools come from. This part looks at one particular use
of them: agents that do data analysis. (An *agent* here is an AI system that takes
steps on its own — it runs code, reads the results and decides what to do next.)
In this part, the gap between what the demos show and what careful measurement
shows is wider than anywhere else in the book.

**The danger here is that automated data science looks great in a demo.** Picture an
agent that loads a dataset, draws twelve charts, fits three models and writes a
summary. It looks as if it did the job. But did it? There is no answer key to check
against. That is exactly why the demo is so convincing: nobody can easily prove it
wrong.

> **The main claim of this part, stated once here and then measured six times:
> benchmarks measure what can be graded, and what can be graded is not where the work is.**
> A *benchmark* is a fixed test that researchers use to score systems. Modelling gets
> $3.3\times$ as much benchmark attention as its share of a working analyst's time;
> question-framing (deciding what to ask in the first place) gets only $0.16\times$
> its share. Only about a third of an analyst's day can be graded at all. In plain
> words: two thirds of the work sits in an area where no benchmark can tell you
> whether things are getting better or worse.

## Where the published numbers actually sit

Here are four results, from four research groups, each using a different way of
grading:

| what | number | source |
|---|---|---|
| Text-to-SQL, realistic databases | **$40.08\%$** execution accuracy vs **$92.96\%$** human | {{cite:li2023bird}} |
| Agentic data science tasks | **$30.5\%$** best-model accuracy | {{cite:huang2024dacode}} |
| ML engineering, real Kaggle leaderboards | **$16.9\%$** of competitions at bronze | {{cite:chan2024mlebench}} |
| End-to-end automated papers | **under \$15** per paper | {{cite:lu2024aiscientist}} |

A few words on the rows. *Text-to-SQL* means turning a question in plain English into
a database query. *Execution accuracy* means the query, when run, gives the right
answer. *Kaggle* is a website that runs data science competitions; "bronze" is the
lowest medal level.

The four results agree on one pattern: the demos are impressive, but the systems
finish few real tasks. And all four only measure inside the third of the work that
can be graded.

## The organising idea

**Every result in this part comes from one question: where is the verifier?** A
*verifier* is anything that can check whether a piece of work is right.
{{ch:as-specialized}} found that how far an agent can go in a field depends on
whether it can check its own work. Apply that one idea to each stage of an
analysis, and it explains four things. It explains which tasks benchmarks cover. It
explains how errors spread from stage to stage. It explains how the systems fail.
And it explains where human checking should go.

```text
   CHAPTER                   THE DECISION IT OWNS       WHAT DECIDES IT
   ───────────────────────   ────────────────────────   ─────────────────────────
   177 the stack             what to automate first     the Amdahl share
   178 text-to-SQL           where to invest            grounding, not syntax
   179 agentic EDA           how much to explore        whether there is a holdout
   180 AutoML                whether to trust a score   the search size
   181 autonomous work       whether to trust a judge   generator-judge correlation
   182 oversight             where the human goes       where nothing else checks
```

A few of these terms will be explained properly in their chapters. Briefly: the
*Amdahl share* is the fraction of total time a stage takes. *Grounding* means
matching the words in a question to the right columns and values in a database.
*EDA* (exploratory data analysis) is poking around in data to find patterns. A
*holdout* is data you set aside and never look at until the very end. *AutoML* is
software that tries many models automatically and picks the best.

**And there is a common thread the part did not set out to find.** Three chapters,
working separately, ended up pointing at the same missing number:

| Chapter | The search | The unreported denominator |
|---|---|---|
| {{ch:aids-agentic-eda}} | exploration | how many comparisons were run |
| {{ch:aids-automl}} | model selection | how many configurations were tried |
| {{ch:aids-autonomous}} | self-judged generation | how correlated the judge is |

In each case, the number that gets reported is a best score, or an acceptance rate.
That number depends on a second quantity — and the automation hid that second
quantity from view. In plain words: you are told the best result, but not how many
tries it took to get it. **In each case, the only fix that works without knowing the
missing number is a holdout the search never touched.**

## Ten things worth knowing before you start

**Fully automating modelling speeds up a project by only $1.12\times$.** This comes
from Amdahl's formula, which says how much a whole job speeds up when you speed up
one part. The formula uses only the share of time that part takes. It does not care
how hard the part is, or how much attention benchmarks give it. Modelling's share is
small precisely because it was easy enough to check that people made it efficient
first. Even if you automated everything that can be graded, perfectly, the whole
project would speed up by under $2\times$.

**Text-to-SQL's problem is not SQL.** On a clean benchmark database, mistakes in
building the SQL cause $41.9\%$ of failures. On a realistic database they cause only
$5.7\%$, and grounding errors cause $94.2\%$. Perfect SQL writing would add $+0.4$
points of accuracy; perfect grounding would add $+47.8$. A human analyst scores
$92.96\%$ because of two years spent at the company learning what things mean, not
because they write better SQL.

**$61\%$ of wrong queries run without errors and return rows.** That is because a
grounding error *is* a well-formed query — it just asks about the wrong thing.
Checking whether a result is empty catches $21$ points of errors at no extra cost,
since the query has already run.

**More exploration finds no more real effects.** As the number of comparisons went
from ten to nine hundred, the number of true findings stayed at $4.3$. The number of
false ones went from $0.18$ to $44.6$. A human exploring for an afternoon reports
$5.0$ findings, of which $4.3$ are real. An agent exploring for an hour reports
$49.1$, of which $4.3$ are real. In plain words: the extra findings are almost all
noise.

**Reasonable data-cleaning choices moved a true effect of $0.30$ anywhere from
$-0.050$ to $0.570$.** The low end even has the opposite sign, and every path was a
choice you could defend. That spread is $6.1\times$ wider than the confidence
interval that gets reported. (A *confidence interval* is the range of uncertainty
that comes from having only a sample of data.) The spread from analysis choices
stays the same size as you add data, while sampling error shrinks like $1/\sqrt{N}$,
where N is the number of data points. So more data makes this problem relatively
worse, not better.

**Automated feature engineering is, by its design, a search for leakage.**
*Feature engineering* means creating new input columns for a model. *Leakage* means
a column that secretly contains the answer. Leaking columns give the biggest boost
on validation data, and the search picks whatever gives the biggest validation
boost. One greedy search scored $0.999$ on validation and $0.620$ once deployed —
no better than the baseline.

**A leakage guard makes your reported number worse and your model better**: $+0.202$
when deployed, against $-0.177$ on the reported score. So any team judged on its
validation score is being judged against the real quality of its own model.

**About a third of AutoML's apparent gain is real.** That share stays the same from
five configurations to two thousand. The reason: the share is a signal-to-noise
ratio, and the search size does not appear in it. Also, a noisier validation score
does not just inflate the number — it *picks a worse configuration*.

**A self-judged pipeline's acceptance rate measures how closely its generator and its
judge agree, not how good the work is.** As their shared bias rose, the acceptance
rate climbed from $32.7\%$ to $84.2\%$. Meanwhile the share that was actually sound
stayed at $14.5\%$. Neither a better judge nor more judges fixes this.

**Generating a result costs \$15; checking it costs about \$2,000 per usable
result.** The famous figure is the price of the half that got cheap. The half that
did not get cheap is the real system.

## What this part deliberately does not cover

**Statistics.** That belongs to {{part:1}}. This part assumes you already know
hypothesis testing, cross-validation and multiple comparisons. It does not teach
them. It uses them to ask what changes when a machine does the searching.

**Data engineering.** Much of the cleaning stage in {{ch:aids-stack}} is really a
sign of problems in the systems that produce the data. Fixing those systems saves
the same share of time (the same Amdahl numerator) and has none of the checking
problems. It is the right thing to invest in, but it is not this book's subject.

**The redesign effect.** {{cite:testini2025dsautomation}} names a third gap: the
value of questions that became cheap enough to ask for the first time. This part
admits that effect many times but never measures it. Every listing prices the same
fixed workload done better. The missing effect points the other way from most of
this part's warnings — it is a reason for more optimism, not less.

**Analysis in specific fields.** The results are about the shape of the analysis
pipeline, not about any one field's methods.

## How to read it

{{ch:aids-stack}} is the foundation. The rest of the part follows from it. Its two
questions — where does the time go, and where is the verifier — lead to every later
chapter.

{{ch:aids-agentic-eda}} and {{ch:aids-automl}} make one argument in two settings.
The second is more convincing if you have read the first. Exploring data and picking
a model are the same kind of search. They hide the same missing number, and they
have the same fix.

{{ch:aids-autonomous}} is where the part's tools meet one specific published system.
Read it alongside {{cite:lu2024aiscientist}} itself, not instead of it.

{{ch:aids-oversight}} is the practical chapter. If you want the rule for where to put
human checking without the working behind it, you can read it first.

> **One thing to notice on a second reading**: {{ch:aids-text-to-sql}} concludes
> that grounding is fixed by writing the company's conventions down in a form a
> computer can run. {{ch:aids-agentic-eda}} concludes that cleaning is fixed by
> spelling out the cleaning policy. {{ch:aids-oversight}} concludes that the stages
> we cannot grade are not impossible to measure — they are just **unspecified**.
> **All three are the same recommendation.** The standards were always there. They
> lived in an experienced analyst's head and were never written down, because
> nobody ever had to. Automation is what forces you to write them down. And once you
> do, that stage moves from ungradeable to gradeable for good.
