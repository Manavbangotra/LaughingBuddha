---
id: part-24-intro
status: draft
---

## What this part is for

{{part:22}} designed the system. {{part:23}} built the machine it runs on. This part covers
what happens in the years after that: running the system, day after day. It opens with one
observation, and that observation shapes everything else in the part.

**Nothing in an AI system holds still, and almost none of the movement is a change anyone
made.**

Here are some examples. A retrieval corpus is reindexed. (The *corpus* is the collection of
documents the system searches for answers. *Reindexing* means rebuilding the search index over
it, so the system now finds slightly different documents.) A tool's latency drifts — the tool
slowly gets faster or slower to reply. A new group of customers arrives with harder questions.
The provider retires a model version. An evaluation set ages, so the test questions no longer
look like real traffic.

None of these is a commit. A *commit* is a recorded change to the code in version control.
None of them appears in a changelog, the list of changes a team keeps. Yet every one of them
changes how the system behaves. The application code is the one thing kept under proper
version control. It is versioned **99%** of the time. But it causes only a minority of the
drift. *Drift* here means the slow change in behaviour over time.

In plain words: the part you track carefully is not the part that moves most.

So the operational question is not "what did we change?" It is "what changed?" And most of the
tools teams own were built to answer the first question, not the second.

> **The rule adopted for this part: every control is judged by what it can bound, not by
> what it reports.** A dashboard that shows spend is not a spend control. A canary that
> serves 1% is not a blast-radius control. A pass rate that has not moved in two years is
> not a quality gate. Each chapter asks what the control actually bounds, and the answer is
> frequently *nothing*.

A *control* is any check or limit meant to keep the system safe. To *bound* something means to
put a hard upper limit on it. A *canary* is a new version that you first show to a small share
of users, to see whether it breaks before everyone gets it. The *blast radius* is how much
damage a bad change can do before you stop it. In plain words: a smoke alarm that beeps is
useful, but it does not put out the fire. This part asks, for each control, whether it can
actually stop the damage, or only tell you about it.

## Where the numbers land

The table below lists the headline number from each chapter. Each one is explained in the
chapter named on its row. Do not worry if they mean little yet. Come back to this table after
reading the part.

| what | number | chapter |
|---|---|---|
| Share of the lifecycle period that is work rather than waiting | **$18\%$** of **847 hours** | {{ch:ops-lifecycle}} |
| Value of moving detection earlier vs shortening the return trip | **$1.03\times$** vs **$1.23\times$** | {{ch:ops-lifecycle}} |
| Reproducibility across ten artefacts, four of them well covered | **$0.27\%$** | {{ch:ops-versioning}} |
| Candidate space a diagnosis must search, unpinned | **66,960** combinations | {{ch:ops-versioning}} |
| Requests exposed to a bad deploy, at every canary share | **93,855** | {{ch:ops-deployment}} |
| Damage a rollback actually recovers | **$10\%$**, **$69\%$** with full mitigation | {{ch:ops-deployment}} |
| Investigations resolved by timing, topology, status and identity | **$14\%$** | {{ch:ops-observability}} |
| Cost of the four densest payload fields vs everything | **\$190** vs **\$10,557** a month | {{ch:ops-observability}} |
| Escape rate for a defective prompt change | **$100\%$**, against code's **$8.3\%$** | {{ch:ops-prompt-versioning}} |
| Evaluation-set coverage after a year, and its reported pass rate | **$16\%$** while reporting **$93\%$** | {{ch:ops-prompt-versioning}} |
| Failing agent traces one engineer can localise per day | **14** of **3,780** | {{ch:ops-agent-tracing}} |
| Steps between a visible agent failure and its cause | **2.7**, and the causing step succeeded | {{ch:ops-agent-tracing}} |
| Overrun permitted by a billing-export cost control | **\$37,845**, **$21\%$** of the monthly budget | {{ch:ops-governance}} |
| Percentile at which mean per-request agent cost sits | **84th** | {{ch:ops-governance}} |

A few notes to make the table easier to read. "Work rather than waiting" means that of the
847 hours, only 18% were spent with someone actually working on the problem. The rest was
waiting. The "1.03 vs 1.23" row compares two ways to speed things up: one is worth 1.03 times,
the other 1.23 times. The 0.27% row is the chance that you can rebuild the exact same
behaviour — about one chance in 370. The 84th percentile means the *average* agent request
costs more than 84 out of every 100 requests do, because a few very expensive requests pull the
average up.

## The organising idea

**Every chapter finds a control that reports without bounding.**

Each part of this book found a different kind of failure in its tools. {{part:22}}'s failure was
a silent instrument: a tool that should have warned you, but said nothing. {{part:23}}'s was a
loud instrument aimed at the wrong quantity: it warned you, but about the wrong thing. This
part's failure is subtler and does more damage over time. It is an instrument that points at
the right thing, reports it accurately, and still cannot act on it.

```text
   CHAPTER                  WHAT THE CONTROL REPORTS   WHAT IT ACTUALLY BOUNDS
   ──────────────────────   ────────────────────────   ────────────────────────
   205 lifecycle            effort spent               nothing — waiting dominates
   206 versioning           code is versioned          0.27% of behaviour
   207 deployment           canary is 1% of traffic    not the blast radius
   208 observability        p99 latency, error rate    14% of investigations
   209 prompt versioning    evaluation pass rate       a distribution from last year
   210 agent tracing        every step succeeded       27% of causes
   211 governance           monthly spend              one loop delay of burn
```

Read the right-hand column from top to bottom. Not one of those controls is broken. Each does
exactly what it was built to do. But each was built for an older kind of system. In that kind
of system, failures announce themselves loudly. The important artefacts are code. And costs go
up in step with simple counts, like the number of requests. **The controls are correct, but the
assumptions underneath them have expired.** That is why nothing on the dashboard turns red.

In plain words: the tools still work perfectly. They are just measuring a world that no longer
exists.

## The three through-lines

Three ideas run through every chapter in this part.

**First: position in time beats strength, in every currency.**

It matters more *when* a control acts than how strong it is. Each chapter puts a price on
delay, in a different unit:

- {{ch:ops-lifecycle}} prices a defect by how long its return trip is — the time to travel back
  from where the problem is seen to where it was caused.
- {{ch:ops-deployment}} prices a regression (something that used to work and now does not) by
  how long the canary took to notice it.
- {{ch:ops-observability}} prices an investigation by whether the needed field was recorded at
  the time the problem happened.
- {{ch:ops-governance}} prices a cost overrun as burn rate times loop delay. The *burn rate* is
  how fast money is being spent. The *loop delay* is how long the cost control takes to notice
  and react. The budget limit itself does not appear anywhere in this product.

Four chapters, four currencies — hours, requests, resolutions, dollars — and one piece of
arithmetic: **cost is rate times delay, and delay is the term you control.** In plain words: a
leaking tap wastes water at a fixed rate, and what you can change is how quickly you notice and
turn it off.

This leads to the part's most useful practical rule. An earlier control is usually *cheaper*
than a later one, because it acts on a smaller quantity. Catching a problem early means there
is less damage to deal with.

**Second: the expensive fix is almost never the one that helps.**

| Chapter | The expensive fix | What actually moves it |
|---|---|---|
| {{ch:ops-lifecycle}} | hire an engineer (39h) | a faster attribution signal (238h) |
| {{ch:ops-observability}} | record everything (\$10,557) | four dense fields (\$190) |
| {{ch:ops-prompt-versioning}} | quadruple the evaluation set | refresh a quarter of it monthly |
| {{ch:ops-agent-tracing}} | triple the triage team | change the trace format |
| {{ch:ops-governance}} | a tighter budget | a five-minute meter |

Look across each row. The fix that works is a change to what you measure, or to the format you
record it in. It costs days. The fix that does not work is adding capacity — more people, more
data, a bigger budget. It costs quarters (three-month blocks of time). For example, in the
first row, hiring an engineer saves 39 hours, while a faster way to find the cause of a problem
saves 238 hours.

That is not a coincidence. Adding capacity speeds up a *rate*. But every limiting constraint in
this part is a *delay* or a *coverage* (how much of the problem your checks actually see).
Neither of those gets better when you speed up a rate. In plain words: hiring more cooks does
not help if the problem is that nobody notices the oven is on fire.

**Third: what is easy to measure is not what binds — and here, it is easy to measure because
somebody is doing it.**

Things get recorded when someone is actively doing them. Things that just happen, with nobody
doing them, go unrecorded. Four examples:

- Effort is recorded because people fill in timesheets. Waiting is not recorded, because nobody
  is working while it happens ({{ch:ops-lifecycle}}).
- Code versioning is visible because each commit is an event. Corpus drift is not visible,
  because reindexing is just a scheduled job ({{ch:ops-versioning}}).
- When a step fails, it is logged, because it raises an exception (an error the program
  reports). But step *successes that were wrong* are not logged ({{ch:ops-agent-tracing}}).
- Spend appears on an invoice because someone bills it. Burn rate does not appear anywhere,
  because nothing emits it ({{ch:ops-governance}}).

**The instrumentation follows the activity, and the failures live in the gaps between
activities.** In plain words: you measure where people are busy, but things go wrong in the
quiet places in between.

## What this part does not settle

Some questions stay open. Here they are, so you know the limits of what follows.

**Every model here assumes gate and detector independence.** A *gate* is a check a change must
pass, such as a code review or a test. *Independence* means each check catches problems without
regard to what the others catch. In reality, reviewers and tests tend to miss the same defects.
Canary reviewers and evaluation sets share blind spots. Recorded trace fields overlap. Each
chapter notes this assumption, and none of them corrects it. All the corrections would push the
same way: the well-instrumented cases are somewhat worse than the models say.

**Drift rates are the parameter everything depends on and nobody measures.** Several results
rest on how fast things drift: how often the evaluation set needs refreshing, which parts most
threaten reproducibility, and how stable costs are. You could estimate these drift figures from
a week of traffic. In practice, people guess them.

**Whether the stuck mode can be detected mid-run is open.** The *stuck mode* is when an agent
keeps going round in circles without making progress. If you could detect it while it is
happening, that one check would replace three separate controls: the cost cap, the step limit,
and the per-step check. {{ch:ops-agent-tracing}} argues for recording certain fields. Those are
the same fields such a detector would need. That is the strongest argument in the part for
building them.

**None of the automated-triage figures are stable.** *Triage* means sorting failures to find
their cause. {{cite:deshpande2025trail}}'s 11% is a 2025 measurement on one corpus of failures.
And that corpus only includes failures that someone was able to label by hand. That selection
bias pushes in an unhelpful direction: the hard cases are left out. Model improvement pushes in a
helpful direction. This part does not know which effect moves faster.

## How to read this part

{{ch:ops-lifecycle}} is short, but everything rests on it. Its return-trip result comes back in
four later chapters. It also corrects the popular advice to "shift left" — to test earlier in
the process. That correction is the single most useful idea here to carry to other work.

If you are running a system today, rather than reading straight through, start with three quick
wins. {{ch:ops-observability}}'s four dense fields and {{ch:ops-governance}}'s token meter each
take an afternoon of work. Both use data the request handler (the code that answers each
request) already holds. Both are usually missing. {{ch:ops-prompt-versioning}}'s format check is
a third. The three together cost about a week. Each one replaces a control that currently bounds
nothing.

If you run agents specifically, read {{ch:ops-agent-tracing}} first. Its finding is that the
step that caused the failure *succeeded*. That finding breaks the monitoring most agent
deployments start with, because that monitoring only watches for steps that fail.
