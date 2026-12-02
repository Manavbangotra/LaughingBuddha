---
id: ops-agent-tracing
number: 210
part: XXIV
tier: full
status: draft
requires: [semantic-failure-has-no-instrument, attribution-needs-payload-not-timing,
           uniform-sampling-misses-rare-failures, reproducibility-is-a-product-over-artefacts]
provides: [triage-capacity-is-the-binding-constraint, structure-improves-both-channels,
           cause-distance-drives-triage-cost, record-beats-replay]
citations: [deshpande2025trail, cemri2025mast, sculley2015, breck2017]
---

## 1. Learning Objectives

An *agent* is an AI system that works in several steps: it plans, calls tools, reads the
results and decides what to do next. A *trace* is the record of one agent run, step by step.
*Triage* means looking at a failed run and working out what went wrong and where.

By the end of this chapter you will be able to:

- Compute how many failing traces your team can triage in a day, compare that with how many
  arrive, and show that neither people nor automated tools can keep up.
- Explain why the *structure* of a trace (what it records, and how it is laid out) is the only
  lever that helps both people and automated tools at the same time.
- Measure the distance, in steps, between the step where an agent failure becomes visible and
  the step where it was caused.
- Explain why checking each step for correctness catches almost none of these failures.
- Rank the fields you could record in a trace by how many minutes of triage each one saves for
  each unit of work it takes to add.
- Decide when it is better to record the agent's state as it runs, and when it is better to
  re-run (replay) the agent to see what happened.

## 2. Why This Matters

Picture an agent service that handles 42,000 requests a day, and 9% of them fail. That gives
you **3,780 failing traces a day**. Suppose one engineer needs 26 minutes to find where a
single trace went wrong. To *localise* a failure means to find the step where it happened. At
that speed one engineer localises **14 traces a day — 0.4%** of the failures. Twenty-five
engineers reach **9.2%**. To clear just one day's failures, you would need **273
engineer-days** of work ({{eq:triage-capacity-is-the-binding-constraint}}). In plain words:
every single day, the pile grows far faster than any team could shrink it.

Handing the job to a machine does not save you either. {{cite:deshpande2025trail}} built a
benchmark for exactly this task. A *benchmark* is a fixed test set used to score systems. Here
the task was finding the problem inside an agent trace that experts had already labelled. The
best model they tested got it right **11%** of the time. Running that model over every failing
trace costs $1,285 a day. It correctly localises **416** traces. That leaves **3,364** traces
either wrongly diagnosed or not diagnosed at all.

Now combine both. Twenty-five engineers *plus* the model running on every failing trace still
leave **79.8%** of failing traces untriaged. Untriaged means nobody has worked out what went
wrong with them.

So adding more capacity, of people or of machines, is not the answer. What matters is how many
minutes each trace takes to read, and how accurate each diagnosis is. Both of those depend on
what the trace contains ({{eq:structure-improves-both-channels}}). Suppose you add four things
to each trace: clear markers for where each step starts and ends, the inputs and outputs of
every tool call, the agent's state in the middle of the run, and links that show which step
used which earlier result. Then automated localisation rises from **11% to 44%**. That is
**4.0×** as good, four times as many traces correctly diagnosed. Human triage falls from
**26.4 minutes to 4.8** per trace.

The second half of the chapter asks what that structure must contain. The answer comes from
something agent failures have that single-question failures do not. The failure shows up at one
step, but the cause sits **2.7 steps earlier on average**
({{eq:cause-distance-drives-triage-cost}}). If you check every step for correctness, you catch
only **27%** of these failures. Why so few? Because in **86%** of cases the step that caused
the problem *succeeded*. It ran, returned something, and looked fine.

## 3. Prerequisites

This chapter builds on four results from earlier chapters. Here is a short reminder of each.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} is the ancestor of this
chapter's main negative result. That earlier result said that a *semantic* failure (one where
the meaning is wrong, even though nothing crashed) has no built-in alarm. Checking each step of
an agent is really just a *health check* under another name. A health check asks "is this
component up and answering?". It fails here for the same reason it failed there: the step
returned, in the expected shape, but with the wrong content.

{{eq:attribution-needs-payload-not-timing}} from {{ch:ops-observability}} showed that timing
data (how long things took) cannot tell you the cause of a semantic failure. The *payload* —
the actual content that went in and came out — can. This chapter applies that idea to a
sequence of steps rather than a single call. In a sequence, the payload that matters is the
*intermediate* one, produced partway through, not the final answer.

{{eq:uniform-sampling-misses-rare-failures}} from the same chapter showed that picking records
at random misses rare failures. Here it decides which traces you record in full detail.
{{sec:10-production-considerations}} connects the two ideas.

{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} says what you need
before you can re-run a past request and get the same result: every *artefact* (model version,
prompt, data, tool version, and so on) must be pinned down. That is rare in practice, and its
rarity is why recording wins over replaying.

{{cite:cemri2025mast}}'s list of the ways multi-agent systems fail is the real-world background.
It shows that failures are spread across the whole run, not bunched up at the end.

## 4. Intuitive Explanation

A single-turn request has one place to look. A *single-turn* request is one question and one
answer. The prompt went in, the answer came out. If the answer is wrong, the problem is in the
model, the prompt, or the retrieved context (the documents fetched to help answer). That is
three suspects, all visible, all in one record.

An agent request is a sequence. The agent plans. It calls a tool and reads the result. It
decides what to do next, calls another tool, changes its plan, and finally answers. In the
numbers used here, that takes seven steps on average. When the answer is wrong, the mistake
entered somewhere in that sequence. Then it was carried forward through every decision that
came after it.

That changes the question. It is no longer *what failed*, but *where did this go wrong*. The
first question has a short list of answers. The second question has a whole space you must
search. Think of a wrong answer on a maths exam. On a one-line question, you look at one line.
On a long proof, the slip could be on any line, and every line after it is also wrong.

Now think about volume. A service that handles 42,000 agent requests a day with a 9% failure
rate produces nearly four thousand failing traces every day, each about seven steps long.
Reading one carefully takes around twenty-six minutes. You are rebuilding a chain of reasoning
from what it left behind, like a detective working from clues. An engineer with six productive
hours a day can read fourteen.

Fourteen against three thousand seven hundred and eighty.

This is not a staffing gap you can close by hiring. To clear one day's failures completely
takes 273 engineer-days. At normal salaries, that is fifty-three million dollars a year just to
stop the backlog from growing. Nobody is going to pay for that. So the honest way to describe
human triage here is not *partial coverage*. It is **sampling**: you look at a small handful
and hope it represents the rest. And the size of that handful is set by however many people you
happen to have, which is a strange way to decide what you look at.

The obvious alternative is to let a model read the traces. {{cite:deshpande2025trail}} measured
how well that works on a benchmark built for the task. The best model reached eleven percent.
Eleven percent is not a partial solution either. It means nearly nine in ten automated
diagnoses are wrong. A wrong diagnosis is worse than no diagnosis, because someone will act on
it.

So both channels, people and machines, fall far short, and neither grows to fit the problem.
What is left?

Minutes per trace, and accuracy per trace. Both are properties of the trace, not of the person
or model reading it. And here is the striking part, the reason this chapter exists: the *same*
structural features improve both. Picture a trace that has clear step boundaries, recorded tool
arguments and results, saved intermediate state, and links showing which step used which
earlier output. That trace is faster for a person to read. It is *also* easier for a model to
find the problem in. Human triage falls from 26.4 minutes to 4.8. Model accuracy rises from 11%
to 44%.

Trace structure is the only lever in this chapter that improves both channels at once. It is
also the one nobody budgets for. A trace format does not look like an investment in
reliability. It looks like logging, and logging rarely gets a budget.

The second half of the chapter asks what that structure must contain. The answer comes from
measuring the thing that makes agent failures hard.

Take a failing agent run and ask two questions. At which step did the failure become *visible*?
At which step was it *caused*? Usually those are not the same step. Here is a typical chain.
The answer was wrong because a decision was wrong. The decision was wrong because a tool
returned something odd. The tool returned something odd because its arguments were built from
a retrieval that missed the right document. The visible failure is at the end. The cause is
several steps back. In the numbers used here, it is 2.7 steps back on average.

That distance is the whole cost. If the cause is at the visible step, it takes 3.1 minutes to
find. If the cause is six steps back, it takes 67.3 minutes. Every step in between has to be
rebuilt in your head. You have to work out what each step must have been holding to produce
what the next step did.

And here is why the obvious fix does not help. The natural reaction to "the cause is at an
earlier step" is "then check every step." Validate each tool call. Test each output. Raise an
alarm when a step fails.

That catches 27% of these failures. The reason sits in the other 73%: **the step that caused the
failure succeeded.** A tool that returns well-formed, believable, wrong data has not failed. A
retrieval that returns documents — just not the right documents — has not failed. A plan that
is wrong from the start runs perfectly, one correct step after another. A write that corrupts
the agent's working data still succeeded as a write.

Only one category is caught reliably: the tool that really did return an error. That is 14% of
failures.

This is {{ch:sd-architecture}}'s third property showing up again in agent form, and it settles
the design question. If checking each step cannot find the cause, the trace must keep enough
information for someone to find it afterwards. That means recording what each step *held*, not
just whether it *worked*.

The good news in the numbers is that the two cheapest fields do most of the work. Both are
things the agent framework (the software library that runs the agent) already has in memory at
the moment it throws them away. Step boundaries and tool arguments do not need to be worked out
or guessed. They are variables that existed and simply were not written down.

## 5. Formal Explanation

Now the same ideas with symbols. Let $R$ be requests per day and $f$ the failure rate. Then the
number of failing traces arriving per day is $\Lambda = R f$. Let $m$ be the minutes needed to
localise one trace. Let $h$ be the productive triage hours per engineer per day, and let $N$ be
the number of engineers. Human triage capacity is then $N h \cdot 60 / m$ traces per day. (The
60 turns hours into minutes.) The share of failures covered is that capacity divided by
$\Lambda$. In plain words: how many traces your team can read, divided by how many arrive.

The automated channel works differently. It can handle almost any number of traces, at a cost
$c$ per trace. But its accuracy is $A < 1$, meaning it is sometimes wrong. So if it covers a
share $\sigma$ of the traces, it localises $\Lambda \sigma A$ correctly. It leaves
$\Lambda \sigma (1 - A)$ with a *wrong* diagnosis. That is not the same as leaving them alone,
because a wrong answer misleads people.

Now combine the channels. People take what the automation could not localise, up to their
capacity. So the number of traces left untriaged is

$$\Lambda - \Lambda \sigma A - \min\left(\frac{Nh \cdot 60}{m},\; \Lambda(1 - \sigma A)\right).$$

Read it left to right: start with all failing traces, take away the ones the model got right,
then take away the ones people could get to. Both amounts you take away are small. The first is
small because $A$ is small. The second is small because $Nh
\cdot 60 / m$ is small compared with $\Lambda$. You cannot raise $N$ (more people) or $\sigma$
(more automated coverage) enough to matter. That is the result.

What *can* move is $m$ and $A$. Both depend on the trace's structure, which we call $S$. So we
write them as $m(S)$ and $A(S)$. The human channel gets better as $m$ falls (faster reading).
The automated channel gets better as $A$ rises (more accurate diagnosis). The real-world claim
of this chapter is that the same $S$ does both.

For the second half of the chapter, let $d$ be the number of steps between the visible failure
and its cause. Each distance has a probability $p_d$ (how often a failure has that distance).
The cost of localising grows *superlinearly* in $d$. That means it grows faster than in a
straight line: doubling the distance more than doubles the cost. The reason is that every step
in between must be rebuilt, and rebuilding gets harder as the chain gets longer. We model this
as $T(d) = t_0 (d+1)(1 + \beta d)$.

Recording a field $k$ removes a share $\gamma_k$ of the rebuilding work, because that state no
longer has to be guessed. A *field* here is one kind of information written into the trace, such
as tool arguments. When you record several fields, their effects multiply:
$T' = T \prod_k (1 - \gamma_k)$. Each field also costs some effort $e_k$ to add. So you should
build them in order of $\gamma_k / e_k$: the time saved for each unit of effort, best first.

Finally, replay. Suppose the run is *reproducible*, meaning every artefact is pinned in
{{ch:ops-versioning}}'s sense. Then you can run it again with full logging switched on and watch
the intermediate state directly. That is cheaper than reading any trace. If the run is not
reproducible, replay is impossible at any price. Recording is then not the cheaper option. It is
the only option.

## 6. Mathematical Foundation

Here is the constraint that governs the whole chapter: triage capacity compared with the
arrival rate of failures.

$$C = \frac{N h \cdot 60}{m} \quad \text{against} \quad \Lambda = R f, \qquad \text{covered} = \frac{C}{\Lambda}$$ (eq:triage-capacity-is-the-binding-constraint)

Here C is capacity (traces your team can read per day) and "covered" is the share of failures
someone actually looks at. With $R = 42{,}000$, $f = 0.09$, $h = 6$, $m = 26$: one engineer
covers $0.4\%$ and twenty-five cover $9.2\%$. The automated channel adds $\sigma A$, where
$A = 0.11$ {{cite:deshpande2025trail}}. That can never go above $11\%$, however much you spend,
because even full coverage is capped by the model's accuracy.

Both channels depend on the same structural variable, and better structure pushes both the
right way:

$$\frac{\partial m(S)}{\partial S} < 0 \quad \text{and} \quad \frac{\partial A(S)}{\partial S} > 0 \;\Longrightarrow\; \frac{\partial}{\partial S}\left[\frac{Nh \cdot 60}{m(S)} + \Lambda \sigma A(S)\right] > 0$$ (eq:structure-improves-both-channels)

In plain words: better structure makes minutes per trace go down and accuracy go up. Both of
those raise the total number of traces correctly localised. This is the only term in the model
with that property. Hiring more engineers raises the first term and leaves the second
unchanged. Buying more automated coverage raises the second and leaves the first unchanged.

The cost of localising a failure, as a function of how far back its cause sits:

$$T(d) = t_0 (d + 1)(1 + \beta d), \qquad \bar{T} = \sum_d p_d \, T(d), \qquad \bar{T}' = \bar{T} \prod_k (1 - \gamma_k)$$ (eq:cause-distance-drives-triage-cost)

The first part is the cost at one distance. The second is the average cost over all failures,
weighted by how common each distance is. The third is the average after you add recorded
fields. With $t_0 = 3.1$ and $\beta = 0.35$: $T(0) = 3.1$ minutes, $T(6) = 67.3$, and $\bar{T} =
26.4$. So a cause at the visible step takes about three minutes, a cause six steps back takes
over an hour, and the average is about twenty-six minutes. Checking each step catches
$\sum_d p_d \kappa_d = 27\%$. Here $\kappa_d$ is the probability that the causing step visibly
failed, so that a check would notice it.

And the choice between recording and replaying. In most systems this is not really a cost
comparison at all:

$$T_{\text{best}} = \begin{cases} \min(T_{\text{replay}}, \bar{T}') & \text{if } \rho = 1 \\[4pt] \bar{T}' & \text{if } \rho < 1 \end{cases}$$ (eq:record-beats-replay)

Here $\rho$ is {{ch:ops-versioning}}'s *artefact coverage*: the share of everything a run
depends on that has been pinned so it can be reproduced. If coverage is complete, you take
whichever is faster. If it is not complete, recording is all you have. Replay localises in 11
minutes, compared with a structured trace's 4.8. But replay only works at $\rho = 1$, and that
chapter found full coverage is rarely reached.

## 7. Internal Mechanics

Why does an agent framework produce an unreadable trace by default? Nobody decides to. Three
mechanisms cause it, and each one makes sense on its own.

**The framework logs at the boundary it owns.** An agent library writes one *span* for each
call to the language model and one span for each tool call. (A span is one timed entry in a
trace, covering one operation.) It does this because those are the operations the library
itself performs. It does not record the agent's *state* between those calls. State is just a
local variable inside a loop, not an operation, so nothing logs it. The result: the trace
records every contact with an outside system and none of the reasoning that linked them. That
is exactly the opposite of where the causes sit.

**Tool results are large, so they get cut short.** A retrieval returns eight documents. The
logger writes only the first 512 characters. Cutting things short (*truncation*) is sensible to
keep storage small. But it is fatal for triage. "Retrieval missed the fact" is 21% of failures
here, and it sits three steps back. You can only diagnose it by seeing what the retrieval
actually returned. This is {{ch:ops-observability}}'s payload-versus-timing result again, at a
finer level: the field is there, but it has been emptied.

**Causal links are never saved, because they were never written out.** Say step five uses a
value that step two produced. That connection exists inside the agent's context window (the
text the model sees at that moment) and nowhere else. To rebuild it afterwards, you have to read
step five's prompt and match pieces of text against earlier outputs. That matching is most of
what those 26 minutes are spent on. The framework knew the link at the moment it built the
prompt. It simply had no field to put it in.

The cost curve grows faster than a straight line for the same reason. Finding a cause one step
back means reading one extra step. Finding one six steps back means reading six extra steps
*and* keeping a guess about each step's state in your head while you check the next one. None
of those steps recorded what they held. The $(1 + \beta d)$ term is the cost of that mental
bookkeeping. It is exactly the term that recorded state removes.

There is one more knock-on effect worth naming. Because the trace is unreadable, teams often
triage by re-running the agent on the same input and watching. That works when the run is
reproducible. When it is not, you get a *different* run. If that different run happens to
succeed, people read it as "cannot reproduce, closing the ticket." A real failure mode is then
dismissed by what amounts to a coin flip.

## 8. Implementation

The first listing measures both triage channels, people and automation, against the rate at
which failing traces arrive.

```python {tier=A name=triage-capacity-is-the-binding-constraint}
"""Agent traces arrive faster than anything can triage them, and nothing can triage them.

A single-turn request produces one span worth reading. An agent request produces a
sequence of steps, each with a tool call, a result, and a model decision -- and the
failure is somewhere in the sequence rather than at a point.

cite:deshpande2025trail built a benchmark for exactly this task, localising the issue
inside an annotated agent trace, and the best model tested reached **11%**. Humans do
better and not by enough to matter at volume
(eq:triage-capacity-is-the-binding-constraint).

This listing measures the arrival rate against both triage channels and finds neither
scales, which makes trace STRUCTURE the only lever left.
"""
REQUESTS_PER_DAY = 42000.0
FAIL_RATE = 0.09              # agent requests that end badly
STEPS_MEAN = 7.4
HUMAN_MINUTES_PER_TRACE = 26.0
HUMAN_HOURS_PER_DAY = 6.0     # productive triage hours per engineer
MODEL_ACCURACY = 0.11         # cite:deshpande2025trail, best model on TRAIL
MODEL_COST_PER_TRACE = 0.34

failing = REQUESTS_PER_DAY * FAIL_RATE
print("An agent service at %.0f requests a day, %.0f%% ending badly."
      % (REQUESTS_PER_DAY, FAIL_RATE * 100))
print("That is %.0f failing traces a day, averaging %.1f steps each."
      % (failing, STEPS_MEAN))
print()
print("Human triage capacity, at %.0f minutes a trace." % HUMAN_MINUTES_PER_TRACE)
print()
print(f"{'engineers':>11}{'traces/day':>13}{'share of failures':>20}"
      f"{'days to clear one day':>24}")
print("-" * 70)
cap = {}
for n in (1, 2, 5, 10, 25, 100):
    per_day = n * HUMAN_HOURS_PER_DAY * 60.0 / HUMAN_MINUTES_PER_TRACE
    cap[n] = (per_day, per_day / failing)
    print(f"{n:>11}{per_day:>13.0f}{per_day / failing:>20.1%}"
          f"{failing / per_day:>24.1f}")

print()
print()
print("Automated triage: cheap per trace, and it is right %.0f%% of the time."
      % (MODEL_ACCURACY * 100))
print()
print(f"{'coverage':>11}{'traces/day':>13}{'cost/day':>11}"
      f"{'correctly localised':>22}{'wrong or unlocalised':>23}")
print("-" * 82)
auto = {}
for cov in (0.05, 0.25, 0.50, 1.00):
    n = failing * cov
    correct = n * MODEL_ACCURACY
    auto[cov] = (n, n * MODEL_COST_PER_TRACE, correct, n - correct)
    print(f"{cov:>11.0%}{n:>13.0f}{n * MODEL_COST_PER_TRACE:>11.0f}"
          f"{correct:>22.0f}{n - correct:>23.0f}")

print()
print()
print("Both channels together, and what is left untriaged.")
print()
print(f"{'engineers':>11}{'auto coverage':>15}{'localised/day':>16}"
      f"{'untriaged/day':>16}{'share untriaged':>18}")
print("-" * 78)
both = {}
for n in (2, 10, 25):
    for cov in (0.0, 0.5, 1.0):
        auto_correct = failing * cov * MODEL_ACCURACY
        # Humans triage what automation could not localise, up to capacity.
        remaining = failing - auto_correct
        human = min(cap[n][0], remaining)
        left = remaining - human
        both[(n, cov)] = (auto_correct + human, left)
        print(f"{n:>11}{cov:>15.0%}{auto_correct + human:>16.0f}"
              f"{left:>16.0f}{left / failing:>18.1%}")

print()
print()
print("The arithmetic that matters: how much triage effort a single percentage")
print("point of failure rate costs.")
print()
print(f"{'failure rate':>14}{'traces/day':>13}{'engineers to clear':>21}"
      f"{'annual cost':>14}")
print("-" * 64)
ENG_COST = 195000.0
for fr in (0.01, 0.03, 0.05, 0.09, 0.15):
    f = REQUESTS_PER_DAY * fr
    n_eng = f / (HUMAN_HOURS_PER_DAY * 60.0 / HUMAN_MINUTES_PER_TRACE)
    print(f"{fr:>14.0%}{f:>13.0f}{n_eng:>21.0f}{n_eng * ENG_COST:>14,.0f}")

print()
print("Clearing every failing trace is not a staffing plan. It is a different")
print("company.")

print()
print()
print("So the lever is not capacity. It is minutes per trace -- which structure")
print("controls.")
print()
print(f"{'minutes/trace':>15}{'traces/engineer/day':>22}"
      f"{'engineers for 10%':>20}{'engineers for 50%':>20}")
print("-" * 78)
mins = {}
for m in (26.0, 14.0, 8.0, 4.0, 1.5):
    per_eng = HUMAN_HOURS_PER_DAY * 60.0 / m
    mins[m] = per_eng
    print(f"{m:>15.1f}{per_eng:>22.0f}"
          f"{failing * 0.10 / per_eng:>20.1f}{failing * 0.50 / per_eng:>20.1f}")

print()
print()
print("And the same lever applied to the automated channel: a model localises")
print("better on a trace that is structured for it.")
print()
print(f"{'trace quality':>32}{'model accuracy':>17}{'localised/day at 100%':>24}"
      f"{'vs baseline':>13}")
print("-" * 88)
QUAL = [
    ("raw log lines",           0.11),
    ("+ explicit step boundaries", 0.19),
    ("+ tool inputs and outputs", 0.28),
    ("+ recorded intermediate state", 0.37),
    ("+ causal links between steps", 0.44),
]
qual = {}
for label, acc in QUAL:
    n = failing * acc
    qual[label] = (acc, n)
    print(f"{label:>32}{acc:>17.0%}{n:>24.0f}"
          f"{acc / MODEL_ACCURACY:>12.1f}x")

print(f"""
The capacity table is the first thing to look at and it settles the staffing question
immediately. At {HUMAN_MINUTES_PER_TRACE:.0f} minutes a trace, one engineer triages
{cap[1][0]:.0f} traces a day against {failing:.0f} failing ones -- **{cap[1][1]:.1%} of
them**. Twenty-five engineers reach {cap[25][1]:.1%}.

Clearing a single day's failures would take {failing / cap[1][0]:.0f} engineer-days
(eq:triage-capacity-is-the-binding-constraint). **Human triage is not a partial solution
here. It is a sampling strategy**, and it samples at whatever rate the headcount
happens to allow.

The automated table is the obvious alternative and cite:deshpande2025trail measured its
ceiling. At {MODEL_ACCURACY:.0%} accuracy, running automated triage over every failing
trace costs {auto[1.0][1]:.0f} a day and correctly localises {auto[1.0][2]:.0f} of
{failing:.0f} -- leaving {auto[1.0][3]:.0f} either wrong or unlocalised.

That is not a system anyone can act on. **An eleven percent localisation rate means
nearly nine in ten automated diagnoses are wrong**, and a wrong diagnosis is worse than
no diagnosis because someone acts on it.

The combined table shows the two channels do not rescue each other. With
{25} engineers and full automated coverage, {both[(25, 1.0)][1] / failing:.0%} of failing
traces are still untriaged. The automation removes {MODEL_ACCURACY:.0%} and the humans
remove what they can reach, and the sum is far short.

The failure-rate table is where this becomes a design constraint rather than an
operations problem. Every percentage point of failure rate costs
{REQUESTS_PER_DAY * 0.01 / (HUMAN_HOURS_PER_DAY * 60.0 / HUMAN_MINUTES_PER_TRACE):.0f}
engineers to triage exhaustively. At {0.09:.0%}, exhaustive triage is
{failing / (HUMAN_HOURS_PER_DAY * 60.0 / HUMAN_MINUTES_PER_TRACE):.0f} engineers and
{failing / (HUMAN_HOURS_PER_DAY * 60.0 / HUMAN_MINUTES_PER_TRACE) * ENG_COST / 1e6:.1f}
million a year.

**Nobody is going to staff that**, which means the question is never "how do we triage
everything" but "what do we do with the tiny share we can look at" -- and
ch:ops-observability's sampling result then decides which share that is.

The minutes-per-trace table is the lever that is actually available. Cutting triage from
{26.0:.0f} minutes to {8.0:.0f} takes one engineer from {mins[26.0]:.0f} traces a day to
{mins[8.0]:.0f}, so the engineers needed to cover a tenth of failures falls from
{failing * 0.10 / mins[26.0]:.1f} to {failing * 0.10 / mins[8.0]:.1f}.

**That is a {mins[8.0] / mins[26.0]:.1f}x capacity gain from making traces easier to
read**, and unlike headcount it compounds with the automated channel.

Which the last table shows. The same structural properties that make a trace fast for a
human to read make it tractable for a model: explicit step boundaries, recorded tool
inputs and outputs, intermediate state, causal links. Adding them takes automated
localisation from {MODEL_ACCURACY:.0%} to
{qual['+ causal links between steps'][0]:.0%} --
{qual['+ causal links between steps'][0] / MODEL_ACCURACY:.1f} times more traces
correctly localised, for the same model.

**Trace structure is the only lever that improves both channels at once**, and it is
the one nobody budgets for, because a trace format does not look like a reliability
investment. ch:ops-agent-tracing's second listing takes up what the structure has to
contain.""")
```

## 9. Practical Example

Here is human triage capacity against 3,780 failing traces a day:

```
  engineers   traces/day   share of failures   days to clear one day
----------------------------------------------------------------------
          1           14                0.4%                   273.0
          2           28                0.7%                   136.5
          5           69                1.8%                    54.6
         10          138                3.7%                    27.3
         25          346                9.2%                    10.9
        100         1385               36.6%                     2.7
```

One engineer covers **0.4%**; twenty-five cover **9.2%**
({{eq:triage-capacity-is-the-binding-constraint}}). Clearing one day's failures takes **273
engineer-days**. So human triage here is not partial coverage. It is a sampling strategy, and
the sampling rate is set by headcount, not by any careful choice.

```
   coverage   traces/day   cost/day   correctly localised   wrong or unlocalised
----------------------------------------------------------------------------------
         5%          189         64                    21                    168
        25%          945        321                   104                    841
        50%         1890        643                   208                   1682
       100%         3780       1285                   416                   3364
```

At {{cite:deshpande2025trail}}'s **11%** accuracy, automated triage over every failing trace
costs $1,285 a day. It correctly localises **416 of 3,780**. The other **3,364** are wrong or
not localised, and people act on the wrong ones.

```
  engineers  auto coverage   localised/day   untriaged/day   share untriaged
------------------------------------------------------------------------------
          2             0%              28            3752             99.3%
         10           100%             554            3226             85.3%
         25             0%             346            3434             90.8%
         25           100%             762            3018             79.8%
```

Twenty-five engineers **and** full automated coverage still leave **79.8%** untriaged. The two
channels do not rescue each other. Each one only removes a small slice, and two small slices are
still small.

```
  failure rate   traces/day   engineers to clear   annual cost
----------------------------------------------------------------
            1%          420                   30     5,915,000
            3%         1260                   91    17,745,000
            9%         3780                  273    53,235,000
           15%         6300                  455    88,725,000
```

Every percentage point of failure rate costs **30 engineers** to triage completely. At 9% that
is **273 engineers and $53.2M a year**. Nobody will hire that many people for this. So the real
question is never "how do we triage everything". It is "what do we do with the small share we
can look at".

```
  minutes/trace   traces/engineer/day   engineers for 10%   engineers for 50%
------------------------------------------------------------------------------
           26.0                    14                27.3               136.5
           14.0                    26                14.7                73.5
            8.0                    45                 8.4                42.0
            4.0                    90                 4.2                21.0
            1.5                   240                 1.6                 7.9
```

Cutting triage from 26 to 8 minutes takes one engineer from 14 traces a day to 45. That is a
**3.2× capacity gain from making traces easier to read**, more than three times as much work
done by the same person. And unlike hiring, it adds to the gain on the automated side, as the
next table shows.

```
                   trace quality   model accuracy   localised/day at 100%  vs baseline
----------------------------------------------------------------------------------------
                   raw log lines              11%                     416         1.0x
      + explicit step boundaries              19%                     718         1.7x
       + tool inputs and outputs              28%                    1058         2.5x
   + recorded intermediate state              37%                    1399         3.4x
    + causal links between steps              44%                    1663         4.0x
```

The same features lift automated localisation from **11% to 44%**. That is **4.0×** as many
correct diagnoses, using the same model ({{eq:structure-improves-both-channels}}).

The second listing measures what the structure needs to contain.

```python {tier=A name=cause-distance-drives-triage-cost}
"""In an agent trace, the failure is a step and the cause is an earlier step.

A single-turn failure has one place to look. An agent failure has a chain: the answer was
wrong because a decision was wrong because a tool returned something unexpected because
the arguments were built from a retrieval that missed.

So localisation is not "which step failed" -- it is "how far back from the visible
failure does the cause sit", and the search cost grows with that distance
(eq:cause-distance-drives-triage-cost).

This listing measures the distance distribution, finds what the trace must record to
close it, and shows why per-step correctness monitoring does not find these at all.
"""
import math

# (cause type, share of failures, steps back from the visible failure,
#  P(a per-step check would have caught it at the step where it happened))
CAUSES = [
    ("tool returned an error",        0.14, 0, 0.94),
    ("tool returned wrong data",      0.19, 2, 0.11),
    ("arguments built wrongly",       0.16, 1, 0.42),
    ("retrieval missed the fact",     0.21, 3, 0.08),
    ("plan was wrong from the start", 0.17, 6, 0.05),
    ("state corrupted mid-run",       0.13, 4, 0.22),
]
STEPS_MEAN = 7.4
BASE_MINUTES_PER_STEP = 3.1

print("Where the cause of an agent failure actually sits, relative to the step")
print("where the failure became visible.")
print()
print(f"{'cause':>32}{'share':>9}{'steps back':>13}"
      f"{'per-step check catches':>25}")
print("-" * 80)
tab = {}
for name, share, back, catch in CAUSES:
    tab[name] = (share, back, catch)
    print(f"{name:>32}{share:>9.0%}{back:>13}{catch:>25.0%}")

mean_back = sum(s * b for n, s, b, c in CAUSES)
caught = sum(s * c for n, s, b, c in CAUSES)
print()
print(f"mean distance from visible failure to cause: {mean_back:.1f} steps")
print(f"share a per-step correctness check would catch: {caught:.0%}")

print()
print()
print("Why per-step checks miss most of it: the steps that CAUSE failures mostly")
print("succeed at the time.")
print()
print(f"{'cause':>32}{'step succeeded?':>18}  {'why the check passes':<40}")
print("-" * 92)
WHY = {
    "tool returned an error":        ("no",  "it did not"),
    "tool returned wrong data":      ("yes", "well-formed, plausible, wrong"),
    "arguments built wrongly":       ("yes", "valid arguments, wrong ones"),
    "retrieval missed the fact":     ("yes", "returned documents, not the right ones"),
    "plan was wrong from the start": ("yes", "each step executed correctly"),
    "state corrupted mid-run":       ("yes", "the write succeeded"),
}
for name, share, back, catch in CAUSES:
    ok, why = WHY[name]
    print(f"{name:>32}{ok:>18}  {why:<40}")

print()
print()
print("Triage cost by distance. Without recorded intermediate state, each step")
print("back must be reconstructed by re-reading and inferring.")
print()
print(f"{'steps back':>12}{'share of failures':>20}{'minutes to localise':>22}"
      f"{'weighted':>11}")
print("-" * 68)
raw_total = 0.0
for back in sorted(set(b for n, s, b, c in CAUSES)):
    share = sum(s for n, s, b, c in CAUSES if b == back)
    mins = BASE_MINUTES_PER_STEP * (back + 1) * (1.0 + 0.35 * back)
    raw_total += share * mins
    print(f"{back:>12}{share:>20.0%}{mins:>22.1f}{share * mins:>11.1f}")
print("-" * 68)
print(f"{'MEAN':>12}{1.0:>20.0%}{'':>22}{raw_total:>11.1f}")

print()
print()
print("What each recorded field removes from that cost.")
print()
FIELDS = [
    ("explicit step boundaries",   0.18, 0.5),
    ("tool arguments as sent",     0.22, 1.0),
    ("tool results as received",   0.26, 1.5),
    ("agent state after each step", 0.31, 4.0),
    ("the plan, and revisions to it", 0.15, 2.0),
    ("causal links (this used that)", 0.34, 7.0),
]
print(f"{'field':>32}{'cuts triage by':>17}{'effort':>9}"
      f"{'minutes after':>16}{'per effort':>13}")
print("-" * 88)
cur = raw_total
per = {}
for name, cut, eff in FIELDS:
    saved = cur * cut
    per[name] = (cut, eff, saved, saved / eff)
    print(f"{name:>32}{cut:>17.0%}{eff:>9.1f}"
          f"{cur * (1 - cut):>16.1f}{saved / eff:>13.2f}")

print()
print()
print("Building them in payback order.")
print()
order = sorted(FIELDS, key=lambda f: -((raw_total * f[1]) / f[2]))
print(f"{'after adding':>32}{'minutes to localise':>22}{'effort so far':>16}"
      f"{'vs raw':>10}")
print("-" * 82)
cur = raw_total
eff = 0.0
path = []
for name, cut, e in order:
    cur *= (1 - cut)
    eff += e
    path.append((name, cur, eff))
    print(f"{name:>32}{cur:>22.1f}{eff:>16.1f}{cur / raw_total:>9.2f}x")

print()
print()
print("What that does to the triage capacity from the previous listing.")
print()
FAILING = 42000.0 * 0.09
HUMAN_MIN_DAY = 6.0 * 60.0
print(f"{'trace structure':>32}{'minutes/trace':>16}"
      f"{'traces/engineer/day':>22}{'engineers for 25%':>20}")
print("-" * 92)
for label, mins in (("raw", raw_total),
                    ("+ top two fields", path[1][1]),
                    ("+ top four fields", path[3][1]),
                    ("everything", path[-1][1])):
    per_eng = HUMAN_MIN_DAY / mins
    print(f"{label:>32}{mins:>16.1f}{per_eng:>22.0f}"
          f"{FAILING * 0.25 / per_eng:>20.1f}")

print()
print()
print("And the alternative to recording: re-run the agent and watch. This is the")
print("only way to recover state that was never written down.")
print()
print(f"{'approach':>32}{'minutes':>10}  {'needs':<36}")
print("-" * 82)
REPLAY = [
    ("read the raw trace",             raw_total, "nothing"),
    ("read a structured trace",        path[-1][1], "instrumentation"),
    ("re-run with full logging",       11.0, "reproducibility, ch:ops-versioning"),
    ("re-run and step through",        34.0, "reproducibility and an engineer"),
]
for label, mins, needs in REPLAY:
    print(f"{label:>32}{mins:>10.1f}  {needs:<36}")

print(f"""
The distance table is the structural difference between an agent failure and any other
kind. The failure becomes visible at one step and the cause sits **{mean_back:.1f} steps
earlier on average** (eq:cause-distance-drives-triage-cost), with the largest single
category -- `{max(CAUSES, key=lambda c: c[1])[0]}` at
{max(CAUSES, key=lambda c: c[1])[1]:.0%} -- sitting
{max(CAUSES, key=lambda c: c[1])[2]} steps back.

The second table is why the obvious instrumentation does not help. Per-step correctness
monitoring -- check each tool call, validate each output -- catches **{caught:.0%}** of
these, and the reason is in the last column: **the causing step succeeded.** A tool that
returns well-formed wrong data has not failed. A retrieval that returns documents has
not failed. A plan whose every step executes correctly has not failed.

Only `{CAUSES[0][0]}` at {CAUSES[0][1]:.0%} is caught reliably, because it is the one
category where something actually errored.

That is ch:sd-architecture's third property arriving in agent form: **the step
succeeded and was wrong**, and per-step checks are health checks by another name.

The cost table converts distance into minutes. A failure whose cause is at the visible
step takes {BASE_MINUTES_PER_STEP * 1 * 1.0:.1f} minutes; one six steps back takes
{BASE_MINUTES_PER_STEP * 7 * (1 + 0.35 * 6):.1f}, because each intervening step has to
be reconstructed by reading and inferring what it must have held. The weighted mean is
**{raw_total:.1f} minutes**.

The field table is the intervention. `{order[0][0]}` cuts triage by {order[0][1]:.0%}
for {order[0][2]:.1f} units of effort -- {raw_total * order[0][1] / order[0][2]:.2f}
minutes saved per unit, the best available. `{order[-1][0]}` cuts
{order[-1][1]:.0%} for {order[-1][2]:.1f}.

Built in payback order, the top two fields take triage from {raw_total:.1f} minutes to
{path[1][1]:.1f} for {path[1][2]:.1f} units of effort. All six reach {path[-1][1]:.1f}.

**The two cheapest fields do most of the work**, and both are things the agent framework
already has in memory at the moment it discards them. Step boundaries and tool arguments
are not derived or inferred -- they are variables that existed and were not written down.

The capacity table closes the loop with the previous listing. At raw traces, an engineer
localises {HUMAN_MIN_DAY / raw_total:.0f} a day and covering a quarter of failures needs
{FAILING * 0.25 / (HUMAN_MIN_DAY / raw_total):.1f} engineers. With the top four fields it
is {HUMAN_MIN_DAY / path[3][1]:.0f} a day and
{FAILING * 0.25 / (HUMAN_MIN_DAY / path[3][1]):.1f} engineers.

**A trace format change is worth more than tripling the team**, which is not how trace
formats are usually justified.

The last table is the honest bound. Re-running the agent with full logging localises in
{11.0:.0f} minutes -- better than any structured trace -- and it requires
ch:ops-versioning's reproducibility, which the same team probably does not have. So the
recording approach is not merely a cheaper alternative to replay; **for most teams it is
the only alternative**, because replay requires an artefact-pinning programme that
chapter found is usually incomplete.

Which gives the ordering: pin the artefacts if you can, and until then record the state,
because a trace you can read is the fallback for a run you cannot reproduce.""")
```

Here is where the cause sits, compared with the step where the failure became visible:

```
                           cause    share   steps back   per-step check catches
--------------------------------------------------------------------------------
          tool returned an error      14%            0                      94%
        tool returned wrong data      19%            2                      11%
         arguments built wrongly      16%            1                      42%
       retrieval missed the fact      21%            3                       8%
   plan was wrong from the start      17%            6                       5%
         state corrupted mid-run      13%            4                      22%

mean distance from visible failure to cause: 2.7 steps
share a per-step correctness check would catch: 27%
```

The cause sits **2.7 steps** earlier on average. Checking each step for correctness catches only
**27%**. The next table explains why:

```
                           cause   step succeeded?  why the check passes
--------------------------------------------------------------------------------------
          tool returned an error                no  it did not
        tool returned wrong data               yes  well-formed, plausible, wrong
         arguments built wrongly               yes  valid arguments, wrong ones
       retrieval missed the fact               yes  returned documents, not the right ones
   plan was wrong from the start               yes  each step executed correctly
         state corrupted mid-run               yes  the write succeeded
```

**The step that caused the failure succeeded** in five of the six categories. Together those
five cover 86% of failures. Only the tool that really returned an error is caught reliably.

```
  steps back   share of failures   minutes to localise   weighted
--------------------------------------------------------------------
           0                 14%                   3.1        0.4
           1                 16%                   8.4        1.3
           2                 19%                  15.8        3.0
           3                 21%                  25.4        5.3
           4                 13%                  37.2        4.8
           6                 17%                  67.3       11.4
--------------------------------------------------------------------
        MEAN                100%                             26.4
```

Distance turns into minutes: **3.1** at the visible step, **67.3** six steps back, and a
weighted average of **26.4** ({{eq:cause-distance-drives-triage-cost}}). "Weighted" means each
row counts in proportion to how often that distance happens.

```
                           field   cuts triage by   effort   minutes after   per effort
----------------------------------------------------------------------------------------
        explicit step boundaries              18%      0.5            21.6         9.50
          tool arguments as sent              22%      1.0            20.6         5.81
        tool results as received              26%      1.5            19.5         4.57
     agent state after each step              31%      4.0            18.2         2.05
   the plan, and revisions to it              15%      2.0            22.4         1.98
   causal links (this used that)              34%      7.0            17.4         1.28
```

In this table, "effort" is a rough unit of engineering work to add the field. "Per effort" is
minutes saved for each unit of effort, so a higher number means a better deal.

```
                    after adding   minutes to localise   effort so far    vs raw
----------------------------------------------------------------------------------
        explicit step boundaries                  21.6             0.5     0.82x
          tool arguments as sent                  16.9             1.5     0.64x
        tool results as received                  12.5             3.0     0.47x
     agent state after each step                   8.6             7.0     0.33x
   the plan, and revisions to it                   7.3             9.0     0.28x
   causal links (this used that)                   4.8            16.0     0.18x
```

**The two cheapest fields do most of the work.** They take triage from 26.4 minutes to 16.9
for 1.5 units of effort. Both are variables the framework already holds and then throws away.
The last column shows the time as a fraction of the raw time: 0.18x means about a fifth.

```
                 trace structure   minutes/trace   traces/engineer/day   engineers for 25%
--------------------------------------------------------------------------------------------
                             raw            26.4                    14                69.3
                + top two fields            16.9                    21                44.3
               + top four fields             8.6                    42                22.6
                      everything             4.8                    74                12.7
```

To cover a quarter of failures you need **69.3 engineers** with raw traces, but only **22.6**
with the top four fields. **A change to the trace format is worth more than tripling the
team.**

```
                        approach   minutes  needs
----------------------------------------------------------------------------------
              read the raw trace      26.4  nothing
         read a structured trace       4.8  instrumentation
        re-run with full logging      11.0  reproducibility, ch:ops-versioning
         re-run and step through      34.0  reproducibility and an engineer
```

Replay localises in **11 minutes**. That is slower than a fully structured trace and faster than
a raw one. But it only works where {{ch:ops-versioning}}'s artefact coverage is complete
({{eq:record-beats-replay}}). For most teams it is not available at any price.

## 10. Production Considerations

Record step boundaries and tool arguments first. Together they cost 1.5 units of effort and
remove 36% of the triage cost. The framework has both in memory at the very moment it drops
them.

Record tool results in full, without truncation, for failing traces. Truncation is the right
default to keep storage small, but it is fatal for the 21% of failures that are retrieval
misses. The fix is a *fidelity tier* — a rule that keeps more detail for some traces than
others — not one global size limit for everything.

Save causal links when the prompt is assembled. The link between step five and step two exists
while the prompt is being built and nowhere after that. So it is almost free to record at that
moment, and expensive to rebuild at any later time.

Do not make per-step correctness alarms your main control. They catch 27%. The 73% they miss
are the categories where the step succeeded, and that is where your effort should go instead.

Set trace detail by outcome, not the same for every request. Keep full detail on failures, plus
an even random sample of the rest. This is {{ch:ops-observability}}'s *stratified* design
(sampling separately from different groups) applied to a different set of fields.

Report the cause-distance distribution as a metric. It is the one number that tells you whether
your instrumentation points at the right steps. You can compute it from incidents you have
already solved.

Treat replay as a bonus, not a plan. It is faster than reading a raw trace, but it needs an
artefact-pinning programme that most teams have not finished.

## 11. Common Mistakes

**Treating a per-step alarm as full coverage.** It covers 27%. And the failures it misses are
not random. They are always the same kinds, the ones where the step succeeded.

**Truncating tool results the same way everywhere.** The cut removes exactly the content that
diagnoses the largest failure category.

**Choosing trace fields by how complete the trace feels.** Rank them by minutes saved per unit
of effort instead. The two cheapest fields give most of the gain.

**Planning triage as a headcount problem.** Twenty-five engineers reach 9.2%. A format change
reaches further, for a small part of the cost.

**Trusting an automated diagnosis that is 11% accurate.** Nine in ten are wrong, and someone
acts on them.

**Assuming you can always replay.** Replay needs reproducibility, and {{ch:ops-versioning}}
found that is usually incomplete.

## 12. Failure Modes

**A non-reproducible re-run closes the ticket.** The agent is run again, succeeds by chance, and
a real failure mode is dismissed by a coin flip.

**A structured trace with empty payloads.** Every field is present but cut short. The trace
looks well instrumented and diagnoses nothing.

**Automated triage driving a runbook.** A *runbook* is a set of automatic fix-up actions. The
11% localisation is wired straight to an automatic fix. So 89% of the time, the fix is applied
to the wrong component.

**Causal links guessed after the fact.** Matching pieces of text between prompts and earlier
outputs produces links that are usually right and sometimes confidently wrong. Confidently wrong
links are worse than no links.

**Sampling that drops the failures.** A uniform trace sample at a low rate misses the rare
categories completely. This is {{eq:uniform-sampling-misses-rare-failures}} applied to traces.

**Mistaking triage capacity for the failure rate.** The number of failures someone localised is
read as the number of failures that happened. So a team that triages 9% believes its failure
rate is a tenth of what it really is.

## 13. Alternatives

**Full session recording.** Capture everything, in full detail, for every request. There is no
distance problem. But the storage bill grows with traffic, not with failures, so it gets large
fast.

**Deterministic replay infrastructure.** Pin every artefact and record every random choice, so
that any run can be repeated exactly. *Deterministic* means the same input always gives the same
result. This is the best answer available, and the hardest one to set up first.

**Step-level checks on meaning.** Check tool outputs against the properties they should have,
not just their format. This raises the 27%. But it needs you to know what to check, which is the
same problem one level down.

**An LLM judge on the whole trace.** Have a language model score the whole trace instead of
finding the faulty step inside it. This is cheaper. But it answers a different question: whether
the run failed, not where.

**Human review of a stratified sample.** Accept that coverage will always be a sample, and pick
the sample on purpose rather than by whatever capacity you have. It is cheap, it is honest, and
it does not rule out any other option.

## 14. Evaluation

Measure your own cause-distance distribution from solved incidents. Every field ranking in this
chapter depends on it, and you can count it from tickets you already have.

Time your engineers on real traces before and after adding a field. The 18% and 22% used here
are examples. Your own numbers can be measured in an afternoon.

Track the share of failing traces that get any triage at all, and publish it. Most teams do not
know this number. It is usually below ten percent.

Test automated localisation on your own labelled traces instead of trusting a benchmark number.
{{cite:deshpande2025trail}}'s 11% is a ceiling on one specific *corpus* (a fixed collection of
examples). Your traces may score differently.

Audit truncation. Take a sample of failing traces and count how many have a tool result that
was cut off before the part that would have explained the failure.

## 15. Advanced Concepts

The model in this chapter assumes the recorded fields act independently. That is generous. Step
boundaries and causal links overlap a lot. Once you know where each step begins and what it
called, you can work out some of the causal links just by looking. So the multiplying model
$\prod_k(1 - \gamma_k)$ overstates the combined effect. The error is biggest at the end of the
build order. That means the last two fields are worth less than the table suggests. The first
two overlap least, so they are worth roughly what it says. The practical advice stays the same,
and gets a little stronger: build the cheap fields, and treat the expensive ones as optional.

The chapter also treats the cause-distance distribution as fixed. But it depends on how the
agent is designed, not only on how it fails. Consider an agent that re-reads its full history at
every step. It spreads errors further than one that carries a short summary of its state. A
corrupted item stays in its context and keeps affecting decisions. So **architecture choices move
the distance distribution**. A design that limits context length buys you easier diagnosis as
well as lower cost. Neither this chapter nor {{ch:sd-architecture}} models that link. It is the
most interesting open question here.

There is also a selection problem in the 11% figure worth stating plainly. A benchmark of
labelled agent traces is built from failures somebody was able to label. That requires that
somebody could localise them. So the benchmark is drawn from the easier, localisable end of the
range. The true accuracy over *all* real production failures is therefore probably lower than
11%, not higher. The bias points in the unhelpful direction.

Finally, the link with {{ch:ops-observability}}'s sampling result is sharper for traces than for
spans. A trace is expensive enough that nobody records all of them in full detail. The failing
ones are exactly the ones worth recording. So the natural design is *outcome-triggered
fidelity*: record full detail when the run fails. That is biased sampling by design. It is fine
for triage, where you want the failures. It is wrong for any rate you calculate from the same
store, which is the mistake {{eq:biased-sampling-distorts-composition}} describes. Keep
the two stores separate. Otherwise the triage collection will quietly turn into the statistics
collection.

## 16. Connection to Previous Chapters

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why per-step
checks catch 27%. The causing step succeeded. That is the same property that defeats health
checks one layer down.

{{eq:attribution-needs-payload-not-timing}} from {{ch:ops-observability}} is extended here from a
single call to a sequence. In a sequence, the payload that tells you the cause is the
*intermediate* state, not the final output.

{{eq:uniform-sampling-misses-rare-failures}} from the same chapter decides which traces get full
detail. {{sec:15-advanced-concepts}} explains why the natural answer for traces is biased by
design.

{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} is what replay
needs. Because it is so rarely met, recording becomes the main path rather than the fallback.

## 17. Exercises

1. Compute your own triage capacity and coverage from your request volume, failure rate, and
   number of engineers. What share of failing traces does anyone actually look at?

2. Take ten solved agent incidents and measure the cause distance in each one. How does your
   distribution compare with the one used here?

3. List the fields your traces do not record yet. Rank them by estimated minutes saved per unit
   of instrumentation effort.

4. Audit truncation in your failing traces. What share lost the tool result that would have
   explained the failure?

5. Model an agent that carries a short summary of its state instead of its full history. How
   much does the cause-distance distribution shift, and what does that do to $\bar{T}$?

## 18. Interview Questions

1. Why does adding engineers not solve agent triage, and what does?

2. We raise an alarm on every failed tool call. What share of our failures will that catch?

3. Where does the cause of an agent failure usually sit, compared with where it becomes visible?
   Why does that matter for what you record?

4. Automated trace triage is 11% accurate. Is it worth running?

5. Which two trace fields would you add first, and why those two?

6. When is replaying the run better than reading the trace?

## 19. Research Questions

1. How does agent design — how much context is carried forward, how state is compressed, how
   deep the planning goes — change the cause-distance distribution?

2. How much of the gap between 11% and human localisation accuracy does trace structure close on
   its own, when measured for real rather than modelled?

3. Are benchmarks of labelled agent traces biased toward failures that are easy to localise, and
   by how much?

4. Can the causal links between steps be recorded reliably at prompt-assembly time, across many
   different agent frameworks?

## 20. Chapter Summary

At 42,000 requests a day and a 9% failure rate, **3,780 traces fail every day**. One engineer
covers **0.4%**, twenty-five cover **9.2%**, and clearing a single day takes **273
engineer-days** ({{eq:triage-capacity-is-the-binding-constraint}}). Automated triage at
{{cite:deshpande2025trail}}'s **11%** correctly localises **416** and gets **3,364** wrong or
leaves them undiagnosed. Twenty-five engineers plus full automation still leave **79.8%**
untriaged.

The lever is trace structure, because it is the only variable that improves both channels.
Human triage falls from **26.4 minutes to 4.8**, and model accuracy rises from **11% to 44%**
({{eq:structure-improves-both-channels}}).

What the structure must hold follows from where the causes sit. The visible failure and its
cause are **2.7 steps** apart on average. The cost rises from **3.1 minutes** at distance zero to
**67.3** at distance six ({{eq:cause-distance-drives-triage-cost}}). Per-step correctness checks
catch only **27%**, because in 86% of cases **the causing step succeeded**.

Step boundaries and tool arguments — 1.5 units of effort — take triage from **26.4 to 16.9
minutes**. All six fields reach **4.8**. At that point, covering a quarter of failures needs
**22.6 engineers instead of 69.3**. Replay is faster than a raw trace, but it needs
reproducibility that most teams do not have ({{eq:record-beats-replay}}).

The uncomfortable part is that none of this is new technology. Every field in the ranking is a
variable the agent framework holds and then drops. It drops them because a trace format has
never looked like an investment in reliability. It looks like logging, so it gets logging's
small budget. Then the team pays for a triage function it cannot afford, to solve a problem
that a *serialiser* — a bit of code that writes data out to a record — would have solved.

Carry forward: **triage capacity is the binding constraint and structure is the only lever on
it**, and **the causing step succeeded, so record what it held**.

## 21. Further Reading

- {{cite:deshpande2025trail}} — the benchmark that measures automated localisation inside agent
  traces, and finds the ceiling this chapter builds on.
- {{cite:cemri2025mast}} — a list of the ways multi-agent systems fail, showing how those
  failures are spread across a run.
- {{cite:sculley2015}} — the "technical debt" view of machine learning systems. Throwing away
  intermediate state is a clear example of that kind of debt.
- {{cite:breck2017}} — a checklist for whether a system is ready for production. Its monitoring
  section was written before agents, and it still asks the right questions.
