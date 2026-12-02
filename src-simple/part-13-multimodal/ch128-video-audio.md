---
id: mm-video-audio
number: 128
part: XIII
tier: full
status: draft
requires: [mm-vlms, mm-vit, mm-segmentation, mm-multimodal-rag,
           llm-long-context, rag-corrective]
provides: [temporal-redundancy, effective-frame-count, event-catch-probability,
           video-token-budget, frame-sampling-policy, audio-as-text-front-end,
           temporal-cascade]
citations: [tong2022videomae, radford2022whisper, ravi2024sam2,
            wang2024qwen2vl, faysse2025colpali, kirillov2023sam]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Measure **temporal redundancy**, which is how much neighbouring frames of a video
  repeat each other. You will be able to explain why a video holds far less
  information than its number of frames suggests.
- Work out how many frames a task needs from the **shortest event you must not
  miss**, rather than from a habit such as "one frame per second".
- Show that two kinds of task, run on the very same footage, can need numbers of
  frames that differ by more than an order of magnitude (more than ten times).
- Split a fixed *token budget* (the number of input pieces the model can take)
  between the number of frames and the detail per frame. You will also recognise
  when no split is good enough.
- Say what audio adds as a *front-end* (a first step that turns sound into text),
  and why it is the easiest modality to add.

## 2. Why This Matters

Video looks like the expensive modality. Mostly it is not. It only looks expensive
because people count frames, and frames are the wrong unit to count.

{{cite:tong2022videomae}} hides (*masks*) **90–95%** of a video and still learns
from it. That number tells you the real situation. Frames next to each other are
nearly identical, so a frame is not an independent observation.
{{sec:9-practical-example}} measures what follows from this. Going from 8 sampled
frames to 256 costs **32× the tokens, the waiting time (*latency*) and the money**.
Yet it raises the number of truly independent views only from **5.99 to 10.77**, a
factor of **1.8**. In plain words: you pay 32 times as much to see less than twice
as much.

**So the design question in video is almost never "how do I model time?" It is
"which frames do I keep?" And for most tasks the honest answer is: remarkably
few.**

But the right number is not a property of video. {{sec:9-practical-example}}
measures two kinds of task on the same footage. A long, ongoing action is
classified correctly **0.945 of the time with 8 frames**, and **0.974 with 256**.
That is thirty-two times the compute for three percentage points. A **0.5-second
event** in the same 60-second video is caught only **0.069** of the time at 8
frames, about 7 times in 100. It is caught every time only at **128** frames.

**Nothing about the video changed between those columns. The task did.**

Video also makes {{ch:mm-vlms}}'s budget two-dimensional. You now spend tokens on
frames *times* tokens per frame, and those two directions compete. At a 256-token
budget, the best split for a question about *space* (a small detail in the picture)
is **1 frame**. The best split for a question about *time* (when or how often
something happens) is **32** frames. Those are opposite ends of the range, on the
same footage, with the same budget.

{{maturity:MATURE}} Frame-sampling VLMs and speech front-ends.
{{maturity:EMERGING}} Promptable temporal propagation
({{cite:ravi2024sam2}}) and long-horizon video understanding.

## 3. Prerequisites

You will need several earlier chapters:

- {{ch:mm-vlms}} for the visual token budget. This chapter multiplies that budget
  by a number of frames.
- {{ch:mm-vit}} for {{eq:patch-compression}}, which sets how much spatial detail
  survives.
- {{ch:llm-long-context}} for what happens with a very long context.
- {{ch:mm-segmentation}} for *masks* (outlines of objects), which
  {{cite:ravi2024sam2}} carries forward through time.
- {{ch:rag-corrective}} for the *cascade* (cheap check first, expensive model only
  where needed) that this chapter recommends.
- {{ch:mm-multimodal-rag}} for indexing what comes out of all this.

## 4. Intuitive Explanation

### A frame is not an observation

Thirty frames per second for sixty seconds is 1800 frames. Feed them all to a VLM
(a vision-language model) at a few hundred tokens each, and you have half a million
visual tokens for one minute of video. That is clearly impossible. It is also
clearly unnecessary, because frames 400 and 401 show the same picture.

**The right question is how many *independent* observations the video contains.**
The answer depends on how fast the scene changes.
{{sec:9-practical-example}} puts it starkly. 8 frames give 5.99 effective
independent views, and 256 give 10.77. **The extra 248 frames added only 4.8
independent observations.** It is like taking 248 more photos of a person sitting
still: you mostly get copies.

{{cite:tong2022videomae}}'s masking ratio of 90–95% is the same fact seen from the
training side. You can throw away almost all of a video and still have a puzzle the
model can solve: rebuilding what was hidden. That would be impossible if each frame
carried its own separate content.

### Which frames, and how many, depends on what you are looking for

Here is the distinction that should replace "one frame per second":

> **Sustained evidence**: what activity is this, what room is it, who is there?
> The answer can be seen in most frames. So a handful of frames is enough, and
> more add almost nothing.
>
> **Momentary evidence**: did the hand leave the shelf, did the sign appear, how
> many times did the door open? The answer exists only in a short window of time.
> You must *land a frame inside that window*.

The second kind is a *coverage* problem, not an accuracy problem. To catch an event
of duration $d$, you need a gap between frames shorter than $d$. So the number of
frames grows as $\text{duration}/d$. **And redundancy does not help at all. The
question is not "what is the scene?" but "did this instant happen?"** Think of a
goal in a football match. Glancing at the TV every five minutes tells you the
teams and the stadium, but you will almost certainly miss the goal.

The measurements: a 3-second event is caught every time at 32 frames. A 0.5-second
event needs **128**. Same video, same model, different question.

**So you can answer "how many frames?" only after you answer "what is the shortest
thing I must not miss?"** If you do not know that number, measure it first. That is
the work to do before you pick a sampling rate.

### Video makes the budget two-dimensional

{{ch:mm-vlms}} spent a token budget on a single image. Video splits that budget in
two:

$$ \text{budget} = \text{frames} \times \text{tokens per frame} $$

Every token you spend on covering more moments in time is a token you do not spend
on detail within each frame. {{sec:9-practical-example}} tries every split. It finds
the best settings for the two kinds of question at **opposite ends**. Reading
something small is best with 1 frame. Counting events is best with 32 frames. Same
budget, same footage.

**No middle setting is good at both.** Some questions need detail *and* timing. For
example: read the licence plate of the car that ran the red light. Such a question
scores only **0.109** at its best split on a 256-token budget. That is not a tuning
failure. The budget simply cannot serve the question.

**And, unusually, spending more does fix it.** The best joint score rises to
**0.309** at 4096 tokens. Most trade-offs in this book do not go away when you pay
more. This one does. So it is a budgeting decision, not a design decision.

### When no split works, stop sampling uniformly

If the budget you need is larger than the budget you have, a better split will not
save you. Instead, **stop spending evenly on a video whose interesting content is
not spread evenly**.

Run something cheap at the full frame rate to suggest candidate moments. That could
be motion detection, a small classifier, or a scene-cut detector. Then run the
expensive model at high resolution on only those moments. This is
{{ch:rag-corrective}}'s cascade, applied along the time axis. It is the standard
design for any video system with a real budget. It is like a security guard who
watches a cheap motion alarm and only rewinds the tape when it beeps.

### Audio is the easy modality

Speech recognition is now a good-enough, off-the-shelf tool
({{cite:radford2022whisper}}). That changes what audio *is* in a system design:
**a front-end that turns one modality into text.** After that step, everything in
{{part:12}} applies unchanged.

This is much easier to plug in than vision. It is why audio pipelines usually
transcribe first and then treat the result as text, rather than using one joint
audio-language model. **The cost is everything speech recognition throws away**:
tone, emphasis, who is speaking, people talking over each other, and non-speech
sounds. For some tasks that matters enormously. For most it does not matter at
all.

## 5. Formal Explanation

### 5.1 Temporal redundancy

Treat the scene as a hidden (*latent*) state $z(t)$ whose *autocorrelation* (how
much it resembles itself a moment later) fades over a timescale $\tau$. Two frames
separated by $\Delta t$ have correlation
$\rho = e^{-\Delta t/\tau}$. So a frame adds new information in proportion
to $1 - \rho$, the part that is not repeated:

$$ n_{\text{eff}}(n) = 1 + \sum_{i=1}^{n-1}\left(1 - e^{-\Delta t_i/\tau}\right) $$ (eq:effective-samples)

For uniform sampling of a video of length $T$, $\Delta t = T/n$, so

$$ n_{\text{eff}} \;\xrightarrow[n \to \infty]{}\; 1 + \frac{T}{\tau} $$ (eq:temporal-redundancy)

**{{eq:temporal-redundancy}} is a hard ceiling.** A 60-second video whose scene
changes on a 6-second timescale contains about **11** independent observations,
however finely you sample it. The measurement was 10.77 at 256 frames. **Sampling
past $n \approx T/\tau$ buys almost nothing for sustained-evidence tasks.** In plain
words: once you have about one frame per "scene change time", more frames are just
copies.

### 5.2 Catching a momentary event

Take an event of duration $d$ that starts at a random time. Uniform sampling at
interval $\Delta t = T/n$ catches it when at least one frame lands inside it:

$$ \Prob[\text{caught}] \approx \min\!\left(1,\; \frac{d}{\Delta t}\right) = \min\!\left(1,\; \frac{n\,d}{T}\right) $$ (eq:event-catch-probability)

**The chance grows in a straight line with $n$ until it hits 1**, and it hits 1 at

$$ n^{*} = \frac{T}{d} $$ (eq:frames-for-event)

At $T = 60$, $d = 0.5$: $n^* = 120$. The measurement reaches 1.000 at 128 frames,
which is the first point tested above 120.

**Notice what {{eq:event-catch-probability}} does not contain: $\tau$.** Redundancy
plays no part here. The two kinds of task follow different equations. That is why a
single frame count cannot serve both.

### 5.3 The two-dimensional budget

$$ B = n_{\text{frames}} \times t_{\text{per frame}} $$ (eq:video-token-budget)

The spatial direction is set by {{ch:mm-vit}}'s {{eq:patch-compression}}. A feature
$s$ pixels wide on a frame $W$ pixels wide survives when $W/\sqrt{t} \le s$. So

$$ t^{*} = \left(\frac{W}{s}\right)^{2} $$ (eq:tokens-for-feature)

The time direction is set by {{eq:frames-for-event}}. So the budget a task really
needs is the **product of two numbers that you can measure separately**:

$$ B^{*} = \frac{T}{d} \times \left(\frac{W}{s}\right)^{2} $$ (eq:required-video-budget)

**{{eq:required-video-budget}} is the chapter's design equation.** Both numbers
come from the task, not the model. You can measure both before choosing anything.
In plain words: how small is the thing you must see, and how short is the moment
you must catch? Multiply the two needs together, and you have your budget.

### 5.4 When the budget is short

If $B < B^{*}$ (you have less than you need), no split satisfies both needs. Score
a joint task by its weaker direction, since a chain is only as strong as its
weakest link:

$$ \text{joint}(n) = \min\!\left(\frac{n d}{T},\; \frac{s\sqrt{B/n}}{W}\right) $$ (eq:joint-video-score)

This is largest where the two directions are equally good. Its value at that point
rises with $B$. The measurements are **0.109 → 0.167 → 0.309** for budgets of 256,
1024 and 4096.

### 5.5 The temporal cascade

Uniform sampling assumes interesting content is spread evenly through time. It is
not. Suppose a cheap detector has recall $r_c$ (the share of real moments it
flags) and costs $c_c$ per frame. It proposes a fraction $\phi$ of the moments:

$$ \text{cost} = c_c N_{\text{all}} + \phi N_{\text{all}} \, C_{\text{VLM}}, \qquad \text{recall} \le r_c $$ (eq:temporal-cascade)

**The expensive model now sees only a fraction $\phi$ of the frames, at full
resolution.** So the budget for each frame it does examine rises by $1/\phi$. This
is {{ch:emb-reranking}}'s cascade and {{ch:rag-corrective}}'s escalation, with time
as the axis. It also inherits their key property: **the ceiling is $r_c$**, the
cheap stage's recall. No quality later in the pipeline can recover a moment the
cheap stage never flagged.

### 5.6 Audio as a front-end

$$ \text{audio} \xrightarrow{\ \text{ASR}\ } \text{text} \xrightarrow{\ \text{everything in Part XII}\ } \text{answer} $$ (eq:audio-front-end)

{{cite:radford2022whisper}} trained on 680,000 hours of *weakly supervised* audio
(transcripts that were imperfect but plentiful). That made the first arrow reliable
enough to treat as basic infrastructure. The design consequence is this: **audio
does not need a joint model, it needs a transcript.** After transcription, the
collection is just text.

What {{eq:audio-front-end}} throws away is real, and how much it matters depends on
the task. It loses *prosody* (tone and rhythm), who is speaking, overlapping speech,
and non-speech events. The right question is whether your task depends on any of
these. **For most tasks it does not. That is why audio is the cheapest modality to
add, and the one people most often over-engineer.**

## 6. Mathematical Foundation

### 6.1 The redundancy ceiling, checked

{{eq:temporal-redundancy}} predicts $1 + T/\tau = 1 + 60/6 = 11$ effective
observations. The measurement at 256 frames is **10.77**. It approaches the ceiling
from below, as expected.

At 8 frames, {{eq:effective-samples}} gives $1 + 7(1 - e^{-7.5/6}) = 1 + 7(0.713)
= 5.99$. That matches the measurement exactly.

**So you can work out the value of the 249th frame in advance.** It is roughly
zero.

### 6.2 The two families, side by side

| frames | $n_{\text{eff}}$ | sustained action | 3 s event | 0.5 s event |
|---|---|---|---|---|
| 8 | 5.99 | **0.945** | 0.425 | 0.069 |
| 32 | 9.32 | 0.968 | **1.000** | 0.259 |
| 128 | 10.54 | 0.973 | 1.000 | **1.000** |
| 256 | 10.77 | **0.974** | 1.000 | 1.000 |

**Read the first and last rows of the action column.** You pay 32× the compute for
0.029 more accuracy. **Then read the last column.** The same 32× is the difference
between 0.069 and 1.000, that is, between almost always missing the event and never
missing it.

The event columns grow in a straight line with $n$ until they reach 1, exactly as
{{eq:event-catch-probability}} says. The values 0.069, 0.140, 0.259, 0.538 double
each time $n$, the number of frames, doubles. **That curve is not levelling off. Each
frame is a separate lottery ticket: it either lands inside the window or it does
not.**

> **MATH NOTE:** {{eq:event-catch-probability}} assumes the event is caught if any
> frame lands inside it. That is optimistic. A frame at the very edge of a motion
> may not show it clearly. In practice the useful $d$ is a bit shorter than the
> event's stated length. So {{eq:frames-for-event}} gives a *lower bound*: the
> fewest frames you could possibly need. The error points in the unsafe direction,
> so sample above $T/d$, not exactly at it.

### 6.3 The required budget, worked

Take the task "read a licence plate (14 px on a 1024 px frame) at the moment a car
passes (2.5 s in a 60 s video)":

$$ t^* = (1024/14)^2 = 5350, \qquad n^* = 60/2.5 = 24, \qquad B^* = 128{,}000 $$

**That is why you cannot solve this task by handing a video to a VLM.** The budget
it needs is two orders of magnitude (about a hundred times) more than a general
model spends on a clip. And {{eq:joint-video-score}}'s best joint score at a
realistic 4096 tokens is **0.309**, right about three times in ten.

Here the cascade is not just an optimisation. It is the only design you can afford.
Detect the car cheaply at the full frame rate. Then spend 5350 tokens on the
two or three frames that matter. The total cost is a few tens of thousands of tokens
instead of 128,000, and you get better coverage too.

## 7. Internal Mechanics

```mermaid {#fig:video-pipeline caption="Uniform sampling against a temporal cascade. The top path spends its budget evenly on a video whose informative content is not evenly distributed; the bottom path spends almost nothing on most frames and the full per-frame budget on the few that matter (eq:temporal-cascade). The cheap detector's recall is the ceiling — a moment it does not propose is never seen."}
flowchart TB
    V["video: T seconds"] --> U["uniform sample n frames"]
    U --> VLM1["VLM at B/n tokens per frame"]
    VLM1 --> A1["answer"]
    V --> CH["cheap detector at full frame rate<br/>motion, scene cut, small classifier"]
    CH --> CAND["candidate moments<br/>fraction phi of frames"]
    CAND --> VLM2["VLM at FULL tokens per frame"]
    VLM2 --> A2["answer"]
    CH -.->|"recall r_c is the ceiling"| CAND
    AUD["audio track"] --> ASR["ASR (cite:radford2022whisper)"]
    ASR --> TXT["transcript -> Part XII applies"]
    TXT --> A2
```

### 7.1 Choosing frames better than uniformly

Uniform sampling (frames at equal gaps) is the default. It is rarely the best use of
a budget:

| Policy | Good for | Cost |
|---|---|---|
| uniform | unknown content, sustained evidence | none |
| scene-cut aligned | edited video, slides, screencasts | trivial |
| motion-triggered | surveillance, sparse activity | small |
| detector-proposed | a known target object or event | a model per frame |
| audio-triggered | anything where speech marks the moment | ASR, already free |

**The last row is under-used.** Think of a meeting recording, a lecture or a
screencast. The *transcript* tells you where the interesting moments are. Lining up
frame sampling with speech is almost free, because you were making the transcript
anyway. (*ASR* means automatic speech recognition.)

### 7.2 Masks through time

{{cite:kirillov2023sam}} draws the outline of an object in an image when you point
at it (a *prompt*). {{cite:ravi2024sam2}} adds a running memory, so a mask you
prompt once is carried forward from frame to frame. **That turns tracking from a
separate field into a segmentation prompt.** In practice, "follow this object" no
longer needs a separate tracker.

The same redundancy argument applies here too. Carrying the mask forward is cheap
precisely because frames next to each other barely differ. So the memory has little
to update.

### 7.3 What audio adds beyond the words

Transcription is the easy 90%. The rest is where the remaining engineering work
lies:

- **Diarisation**: working out who spoke when. You usually need it, and it is
  usually harder than the transcription itself.
- **Timestamps**: needed to line up speech with frames. They are also what makes
  audio-triggered sampling work.
- **Non-speech events**: a door, an alarm, a machine fault. Speech recognition does
  not handle these at all. You need a separate classifier.
- **Prosody**: tone and emphasis. {{eq:audio-front-end}} throws this away, and it is
  truly lost.

**Decide which of these your task needs before you choose a design.** People often
take "we have a transcript" to mean "we have the audio". It does not.

## 8. Implementation

```python {tier=A name=temporal-redundancy}
"""How many frames? The answer is set by the shortest thing you must notice.

cite:tong2022videomae masks 90-95% of a video and still learns from it, which is
the quantitative statement of how little independent information a frame adds:
adjacent frames are nearly identical, so a video is far less information than its
frame count suggests (eq:temporal-redundancy).

The practical question is what sampling rate to use, and the usual answers ("one
frame per second", "eight frames per clip") are stated as though they were
properties of video. They are not. They are properties of the TASK -- specifically
of the shortest event that must be caught (eq:event-catch-probability).

This listing measures two task types on the same videos and finds their frame
requirements differ by more than an order of magnitude.
"""
import numpy as np

rng = np.random.default_rng(113)

DURATION = 60.0            # seconds of video
N_VIDEO = 8000
TAU = 6.0                  # seconds over which the scene meaningfully changes


def sample_times(n):
    """Uniform sampling, the standard scheme."""
    return (np.arange(n) + 0.5) * DURATION / n


def action_accuracy(n, trials=N_VIDEO):
    """A sustained action fills the video. Each sampled frame is a noisy view of
    one persistent latent state, and frames decorrelate over TAU seconds -- so
    extra frames within one TAU add almost nothing (eq:effective-samples)."""
    t = sample_times(n)
    # Effective independent samples: a frame counts fully only to the extent it
    # has decorrelated from the previous one. With one frame there are no gaps,
    # so n_eff is exactly 1.
    if n == 1:
        n_eff = 1.0
    else:
        rho = np.exp(-np.diff(t) / TAU)
        n_eff = 1.0 + float(np.sum(1.0 - rho))
    # Classification accuracy improves with the square root of effective samples.
    return float(1.0 - 0.5 * np.exp(-0.9 * np.sqrt(n_eff))), n_eff


def event_accuracy(n, event_s):
    """A brief event happens once, at a uniformly random time. It is caught only
    if a sampled frame falls inside its window."""
    t = sample_times(n)
    hits = 0
    for _ in range(N_VIDEO):
        start = rng.uniform(0.0, DURATION - event_s)
        hits += int(((t >= start) & (t <= start + event_s)).any())
    return hits / N_VIDEO


FRAMES = (1, 2, 4, 8, 16, 32, 64, 128, 256)

print(f"{DURATION:.0f}-second video; the scene decorrelates over ~{TAU:.0f}s\n")
print(f"{'frames':>8}{'eff. independent':>19}{'sustained action':>19}"
      f"{'3s event':>11}{'0.5s event':>13}")
print("-" * 70)

rows = {}
for n in FRAMES:
    acc, n_eff = action_accuracy(n)
    e3 = event_accuracy(n, 3.0)
    e05 = event_accuracy(n, 0.5)
    rows[n] = (n_eff, acc, e3, e05)
    print(f"{n:>8}{n_eff:>19.2f}{acc:>19.3f}{e3:>11.3f}{e05:>13.3f}")

print(f"""
The effective-independence column is the whole reason video is cheaper than it
looks. Going from 8 frames to 256 -- a factor of 32 in tokens, latency and cost --
raises the number of genuinely independent views from {rows[8][0]:.2f} to
{rows[256][0]:.2f}. Not 32 times more information. About
{rows[256][0] / rows[8][0]:.1f} times, because frames sampled closer together
than the scene's own timescale are near-duplicates of each other
(eq:temporal-redundancy).

That is why the sustained-action column is nearly flat. It reaches
{rows[8][1]:.3f} at 8 frames and {rows[256][1]:.3f} at 256, so thirty-two times
the compute buys {rows[256][1] - rows[8][1]:.3f} of accuracy. For any task whose
evidence persists across the clip -- what activity is this, what room is it in,
who is present -- a handful of frames is genuinely enough, and the instinct to
sample densely is spending a great deal for nothing.

Now the event columns, which is where the flatness stops and where the usual
advice breaks. A 3-second event in a 60-second video is caught
{rows[8][2]:.3f} of the time at 8 frames and {rows[32][2]:.3f} at 32. A
0.5-second event is caught {rows[32][3]:.3f} of the time at 32 frames,
{rows[64][3]:.3f} at 64, and reaches {rows[128][3]:.3f} only at 128 -- the point
at which the sampling interval, {DURATION/128:.2f}s, finally drops below the
event's duration. Before that the curve is not converging; it is just
proportional to the frame count, because each frame is an independent lottery
ticket on a window it either lands in or does not.

Nothing about the video changed between those columns. The task did.
eq:event-catch-probability says catching an event of length d requires a sampling
interval shorter than d, so the frame count scales as DURATION/d -- and it does
not care at all about the redundancy that made the action column flat, because
the question is no longer "what is the scene" but "did this instant occur".

So the two task families have requirements that differ by more than an order of
magnitude on identical footage, and one number cannot serve both. The rule that
follows is concrete: sample at DURATION/d frames where d is the SHORTEST event
you must not miss, and if you do not know d, that is the measurement to make
before choosing a frame rate.

One consequence worth stating because it is uncomfortable. For genuinely brief
events -- a hand leaving a shelf, a single frame of a licence plate -- uniform
sampling is the wrong tool at any affordable rate, and the answer is not more
frames. It is a cheap detector run at full frame rate to propose candidate
moments, with the expensive model looking only at those. That is
ch:rag-corrective's cascade, applied along the time axis.""")
```

The first listing sets the number of frames. The second shows what those frames
cost, because frames are only half of the budget.

```python {tier=A name=video-token-budget}
"""Video makes ch:mm-vlms's token budget two-dimensional, and the axes conflict.

A VLM spends N visual tokens on one image. A video spends frames x tokens-per-frame,
so at a fixed budget B the two multiply out (eq:video-token-budget):

    B = n_frames * tokens_per_frame

Every token spent on temporal coverage is a token not spent on spatial detail,
and vice versa. There is no setting that is generous on both, which makes this a
genuine allocation problem rather than a tuning one.

The two task families from the previous listing want opposite splits. A SPATIAL
question -- read the sign, identify the small object -- needs resolution and
tolerates few frames. A TEMPORAL question -- count the events, order them -- needs
frames and tolerates low resolution. This listing sweeps the split and finds both
optima.
"""
import numpy as np

DURATION = 60.0
BUDGETS = (256, 1024, 4096)
SPLITS = (1, 2, 4, 8, 16, 32, 64, 128)      # frames; per-frame tokens = B / n

FEATURE_PX = 14.0        # the thing to read is 14 px on a 1024 px frame
FRAME_PX = 1024.0
EVENT_S = 2.5            # the thing to count lasts 2.5 seconds


def spatial_score(tokens_per_frame):
    """ch:mm-vit's eq:patch-compression: a feature survives if the patch is no
    bigger than it. Patch side = frame / sqrt(tokens). See eq:tokens-for-feature."""
    if tokens_per_frame < 1:
        return 0.0
    patch = FRAME_PX / np.sqrt(tokens_per_frame)
    return float(np.clip(FEATURE_PX / patch, 0.0, 1.0))


def temporal_score(n_frames):
    """eq:event-catch-probability: an event of EVENT_S is caught when the
    sampling interval is shorter than it."""
    interval = DURATION / n_frames
    return float(np.clip(EVENT_S / interval, 0.0, 1.0))


print(f"{DURATION:.0f}s video, frames {FRAME_PX:.0f}px; spatial target "
      f"{FEATURE_PX:.0f}px, temporal target {EVENT_S:.1f}s\n")

best = {}
for B in BUDGETS:
    print(f"budget B = {B} visual tokens")
    print(f"{'frames':>8}{'tok/frame':>11}{'spatial':>10}{'temporal':>11}"
          f"{'both (min)':>12}")
    print("-" * 52)
    rows = []
    for n in SPLITS:
        tpf = B // n
        sp, tp = spatial_score(tpf), temporal_score(n)
        rows.append((n, tpf, sp, tp, min(sp, tp)))
        print(f"{n:>8}{tpf:>11}{sp:>10.3f}{tp:>11.3f}{min(sp, tp):>12.3f}")
    bs = max(rows, key=lambda r: r[2])
    bt = max(rows, key=lambda r: r[3])
    bb = max(rows, key=lambda r: r[4])
    best[B] = (bs, bt, bb)
    print(f"  best for SPATIAL: {bs[0]} frames    "
          f"best for TEMPORAL: {bt[0]} frames    "
          f"best for BOTH: {bb[0]} frames (score {bb[4]:.3f})\n")

b_small, b_large = best[BUDGETS[0]], best[BUDGETS[-1]]
print(f"""
Within any single budget block, the spatial and temporal columns move in opposite
directions -- one rises as the other falls, because they are reading the same
number from two ends (eq:video-token-budget). The best split for a spatial
question is {b_small[0][0]} frame at B={BUDGETS[0]} and the best for a temporal
one is {b_small[1][0]} -- opposite ends of the sweep, on the same footage and the
same budget. There is no compromise setting that is good at both; there is only a
choice about which question you are asking.

The "both" column makes that concrete by scoring the WORSE of the two, which is
what a question needing detail AND timing actually experiences. At B={BUDGETS[0]}
its best is {b_small[2][4]:.3f} -- the budget simply cannot serve a question that
needs to read something small at a moment it must not miss.

Now compare across budgets. At B={BUDGETS[-1]} the joint best rises to
{b_large[2][4]:.3f} at {b_large[2][0]} frames, so the conflict is not permanent --
it is what a small budget looks like. Buying tokens buys both axes at once, which
is unusual and worth noticing: most trades in this book do not resolve by
spending more.

The practical shape of the answer is therefore to stop treating "how many frames"
as a video question. It is two questions with two different answers:

  What is the smallest thing I must SEE?   -> sets tokens per frame, via
                                              ch:mm-vit's eq:patch-compression.
  What is the shortest thing I must NOTICE? -> sets frame count, via
                                              eq:event-catch-probability.

Both are measurable from the task before any model is chosen, and their product
is the budget you need. If that product exceeds what you can afford, the answer is
not a compromise split -- it is a cascade: a cheap detector at full frame rate to
find candidate moments, then the expensive model at high resolution on only those.
Uniform sampling spends its budget evenly over a video whose interesting content
is not evenly distributed, and that is the assumption to break first.""")
```

## 9. Practical Example

**A frame is not an observation.** Going from 8 sampled frames to 256 costs **32×
the tokens, waiting time and money**. Yet it raises the effective independent views
only from **5.99 to 10.77**, a factor of **1.8**. {{eq:temporal-redundancy}}
predicted the ceiling at $1 + T/\tau = 11$. And {{eq:effective-samples}} predicted
5.99 at eight frames exactly.

**So the sustained-action column is nearly flat**: 0.945 at 8 frames, 0.974 at 256.
**That is thirty-two times the compute for 0.029 more accuracy.** Some tasks have
evidence that lasts: what activity, what room, who is there. For those, a handful
of frames really is enough. Dense sampling spends a great deal for nothing.

**Then come the event columns, where that stops being true.** A 3-second event is
caught 0.425 of the time at 8 frames, and every time at 32. A **0.5-second event**
is caught **0.069** of the time at 8 frames, **0.259** at 32, and **0.538** at 64.
It reaches 1.000 only at **128**. That is where the gap between frames, 0.47 s,
finally becomes shorter than the event.

> **IMPORTANT:** Look at that sequence: 0.069, 0.140, 0.259, 0.538. It **doubles
> each time the number of frames doubles.** That curve is not levelling off. Each
> frame is a separate lottery ticket: it either lands inside the window or it does
> not. This is exactly what {{eq:event-catch-probability}} says, and $\tau$ does not
> appear in that equation at all. **The redundancy that made the action column flat
> has nothing to do with the event column.** Two kinds of task, two equations, one
> video.

**So you cannot answer "how many frames?" without first knowing "what is the
shortest thing I must not miss?"** {{eq:frames-for-event}} gives $T/d$. That is 120
for a half-second event in a minute of video. The measurement reaches certainty at
the first tested point above it.

**Video then makes {{ch:mm-vlms}}'s budget two-dimensional, and the two directions
fight.** At a 256-token budget, the best split is **1 frame** for a question about
space and **32 frames** for a question about time. Those are opposite ends of the
range, on the same footage, with the same budget. A question that needs both scores
**0.109** at its best split.

**That is not a tuning failure. The budget simply cannot serve the question.**
{{eq:required-video-budget}} tells you how far short it falls. Reading a 14-pixel
plate at a 2.5-second moment needs $24 \times 5350 = 128{,}000$ tokens. In plain
words: 24 frames, each needing 5350 tokens of detail.

**Unusually, spending more does fix it.** The best joint score rises **0.109 →
0.167 → 0.309** for budgets of 256, 1024 and 4096. Most trade-offs in this book do
not improve when you pay more. So this one is a budgeting decision, not a design
decision. **That holds until the budget you need is larger than what you can
afford. At that point the cascade is the only design you can afford**, not just an
optimisation.

## 10. Production Considerations

These are the rules to follow in a real video or audio system.

**Measure $d$, the shortest event you must not miss**, before you choose a frame
rate. {{eq:frames-for-event}} then gives you the number of frames.

**Measure $s$, the smallest thing you must see**, and use
{{eq:tokens-for-feature}}. Multiply the two results and you get
{{eq:required-video-budget}}. It tells you in advance whether uniform sampling can
work at all.

**Do not sample densely for sustained-evidence tasks.**
{{eq:temporal-redundancy}} caps what you get back at $1 + T/\tau$.

**Use a temporal cascade whenever $B^* $ is bigger than your budget.** Measure the
cheap stage's *recall*. It is the ceiling for the whole system
({{eq:temporal-cascade}}). A moment it never flags is never seen.

**Line up your sampling with something.** Scene cuts, motion or the transcript all
beat uniform sampling at no extra cost. And the transcript is usually there
already.

**Transcribe audio and treat it as text**, unless your task needs prosody, who is
speaking, or non-speech events. Decide this explicitly.

**Get timestamps from ASR** (automatic speech recognition). They are what makes it
possible to choose frames based on the audio.

**Report frames and tokens per frame separately** in any video benchmark. A single
"token budget" hides how it was split, and the split is the real design decision.

## 11. Common Mistakes

**Quoting a frame rate as if it were a property of video.** It is a property of
the task.

**Sampling densely for action recognition.** The return is capped, so extra frames
are wasted.

**Sampling uniformly to detect brief events.** At any affordable rate, uniform
sampling is the wrong tool here.

**Treating the video budget as one number.** It is the product of two numbers.

**Assuming more frames always help.** {{eq:temporal-redundancy}} says otherwise.

**Ignoring the cheap stage's recall in a cascade**, and then tuning the expensive
stage instead.

**Believing a transcript is the audio.** It throws away prosody, speakers and
non-speech events.

## 12. Failure Modes

Each failure below has a *symptom* (what you see) and a *cause* (why it happens).

**Missed brief events.** Symptom: the system describes videos well but misses the
one moment that mattered. Cause: {{eq:event-catch-probability}} at too low a frame
rate. To detect it, measure recall on a labelled set made specifically of *short*
events.

**Budget wasted on redundant frames.** Symptom: cost grows with video length, but
accuracy does not. Cause: sampling past $T/\tau$.

**Detail lost at high frame counts.** Symptom: dense sampling makes reading small
things worse, not better. Cause: {{eq:video-token-budget}}. The extra frames were
paid for with resolution.

**Cascade recall ceiling.** Symptom: the expensive model is excellent on what it
sees, but overall recall is poor. Cause: the cheap detector never flagged the
moment.

**Transcript-only blindness.** Symptom: a meeting system misses who said
something, or misses that an alarm went off.

**Timestamp drift.** Symptom: the frames and the transcript disagree about when
something happened. So audio-triggered sampling picks the wrong frames.

**Context overflow on long video.** Symptom: quality drops as clips get longer,
even at a fixed frame rate. Cause: {{ch:llm-long-context}}'s dilution, with
frames acting as the distractors.

## 13. Alternatives

| Approach | Trades away | When it wins |
|---|---|---|
| uniform sampling | budget efficiency | unknown content, sustained evidence |
| temporal cascade | cheap-stage recall | brief events, tight budgets — usually |
| dedicated video model | VLM generality | high-volume, one task |
| transcript-only | everything visual | meetings, lectures, podcasts |
| mask propagation ({{cite:ravi2024sam2}}) | needs a prompt | tracking a known object |
| frame-level retrieval ({{ch:mm-multimodal-rag}}) | temporal reasoning | "find the clip where..." |

**The fourth row is worth saying plainly.** For a great many "video" tasks, you do
not need the video at all. A meeting summary, questions about a lecture, a search
index over podcasts: all of these are text problems with a video on the front.
{{eq:audio-front-end}} solves them for the cost of transcription.

## 14. Evaluation

**Measure brief-event recall separately.** It follows a different equation, and an
overall average hides it completely.

**Report frames and tokens per frame**, not just a total.

**Try a range of frame counts and report the whole curve.** The flat part of the
curve is where the savings are, and you cannot see it from a single setting.

**Measure the cheap stage's recall** in any cascade, separately from the accuracy
of the whole pipeline.

**Test on videos as long as yours.** Results on 10-second clips say little about
10-minute recordings, because $T/\tau$ and $T/d$ both grow with $T$.

**For audio, measure diarisation and timestamps separately** from word accuracy.

## 15. Advanced Concepts

**Redundancy as a training signal.** {{maturity:MATURE}}
{{cite:tong2022videomae}}'s 90–95% masking works *because of*
{{eq:temporal-redundancy}}. The redundancy that makes video expensive to process is
the same property that makes it cheap to learn from. Even with most of it hidden,
there is still a puzzle the model can solve.

**Token merging along time.** {{maturity:EMERGING}} Tokens from neighbouring frames
are near-duplicates. So you can merge them along the time axis. This attacks
{{eq:video-token-budget}} directly: more frames with no extra context cost. It is
the most promising direction for understanding long videos. It is also a direct use
of {{ch:mm-vlms}}'s token-pruning idea.

**Streaming memory.** {{maturity:EMERGING}} {{cite:ravi2024sam2}}'s design handles
video as a *stream* with a memory of fixed size, instead of as a fixed clip. That is
what makes videos of any length manageable. It is the same design move as
{{part:17}}'s agent memory.

**Learned frame selection.** {{maturity:EMERGING}} The cascade's cheap stage can be
*learned* end to end against the final task, instead of designed by hand. That turns
{{eq:temporal-cascade}}'s $r_c$ into something you can optimise. This is
{{ch:rag-corrective}}'s learned grader, moved to a different modality.

**Audio is under-used.** {{maturity:MATURE}} The transcript tells you, for free,
when things happen. Yet almost no video pipeline uses it to choose frames. The
cheapest improvement available to most video systems is simple: sample where
someone is talking.

## 16. Connection to Previous Chapters

This chapter draws on many earlier ones.

- {{ch:mm-vlms}}'s visual token budget becomes two-dimensional here
  ({{eq:video-token-budget}}).
- {{ch:mm-vit}}'s {{eq:patch-compression}} supplies the spatial direction, through
  {{eq:tokens-for-feature}}.
- {{ch:llm-long-context}}'s dilution caps the number of frames from the language
  side, as it did in {{ch:mm-vlms}}.
- {{ch:mm-segmentation}}'s masks are what {{cite:ravi2024sam2}} carries forward
  through time.
- {{ch:rag-corrective}}'s escalation and {{ch:emb-reranking}}'s cascade become
  {{eq:temporal-cascade}}, with time as the axis. They keep the cheap-stage recall
  ceiling.
- {{ch:mm-multimodal-rag}} is where the resulting frames and transcripts get
  indexed.
- {{part:12}} applies unchanged to whatever {{eq:audio-front-end}} produces.

## 17. Exercises

1. Derive {{eq:temporal-redundancy}} from {{eq:effective-samples}}. Then compute
   the ceiling for a 10-minute video with $\tau = 4$ s.
2. Use {{eq:frames-for-event}} to find the frames needed for a 0.2-second event in
   a 5-minute video. Is uniform sampling practical?
3. In `temporal-redundancy`, set `TAU = 1.0`. Which column changes and which does
   not? Why?
4. Add an event lasting 10 seconds. At what frame count is it always caught? Does
   that match {{eq:frames-for-event}}?
5. Compute {{eq:required-video-budget}} for reading a 20-pixel timestamp burned
   into a 1920-pixel frame, at a 1-second event, in a 5-minute video.
6. In `video-token-budget`, add B = 16384. Does the best joint score keep rising?
   What does {{eq:joint-video-score}} predict as $B \to \infty$?
7. Model a cascade with {{eq:temporal-cascade}}. Use a cheap detector with recall
   0.9 that fires on 5% of frames. Compare its total cost and recall with uniform
   sampling at the same cost.
8. Take a video task you have. Measure $d$ and $s$, compute $B^*$, and compare it
   with what your model actually spends.

## 18. Interview Questions

1. Why does a video hold less information than its number of frames suggests?
2. How many frames should you sample, and what decides it?
3. Why do action recognition and event detection need different frame rates?
4. What caps the benefit of sampling more frames?
5. Explain the two-dimensional video token budget.
6. A task needs to read something small at a precise moment. What do you build?
7. What is the ceiling on a temporal cascade's recall?
8. When is a "video" task really a text task?
9. What does a transcript throw away, and when does that matter?
10. Your video system describes clips well but misses brief events. What is wrong?

## 19. Research Questions

1. {{eq:temporal-redundancy}} uses a single timescale $\tau$. Real video has many:
   camera motion, object motion, scene cuts. What is the right version with many
   timescales, and does it change how you should sample?
2. Merging tokens along time promises more frames for the same context. How much
   can you merge before you lose information about time? Does that depend on
   $\tau$?
3. {{eq:temporal-cascade}}'s ceiling is $r_c$. Can the cheap stage be trained
   against the final task's loss? How much recall does that gain over a detector
   designed by hand?
4. Audio timestamps locate events in time for free. How much of the frame budget
   can you save by sampling in line with the transcript, across different kinds of
   task?
5. {{eq:event-catch-probability}} assumes that one frame anywhere in the window is
   enough. What is the real effective event length for a VLM? How does it depend on
   motion blur and on how visually obvious the event is?

## 20. Chapter Summary

**Video looks expensive because people count frames, and frames are the wrong
unit.** {{eq:temporal-redundancy}} caps the independent content of a $T$-second
video at $1 + T/\tau$. In the measurements, 32× the frames bought only **1.8×** the
independent observations. {{cite:tong2022videomae}}'s 90–95% masking is the same
fact seen from the training side.

**So sustained-evidence tasks are cheap.** Action classification went from 0.945
to 0.974 across a 32× increase in compute. That is three points for thirty-two times
the bill.

**Momentary-evidence tasks follow a completely different equation.** As frames
doubled, a 0.5-second event was caught 0.069, 0.140, 0.259, then 0.538 of the time.
**That grows in a straight line with $n$; it does not level off.** It reached
certainty only at 128 frames, where the gap between frames finally became shorter
than the event. {{eq:event-catch-probability}} does not contain
$\tau$. **The redundancy that made one column flat is irrelevant to the other.**

**So "how many frames?" cannot be answered on its own.**
{{eq:frames-for-event}} gives $T/d$. And $d$, the shortest thing you must not miss,
is a property of the task that you have to measure.

**Video then makes {{ch:mm-vlms}}'s budget two-dimensional, and the two directions
conflict.** At 256 tokens, the best split is 1 frame for a question about space and
32 for a question about time. A question needing both scores **0.109**.
{{eq:required-video-budget}} explains why. Reading a 14-pixel plate at a 2.5-second
moment needs **128,000 tokens**. That is two orders of magnitude, about a hundred
times, more than a general model spends on a clip.

**Unusually, buying more resolves the conflict.** The best joint score rose from
0.109 to 0.167 to 0.309 as the budget grew. **That holds until the budget you need
is more than you can afford.** At that point the temporal cascade is not an
optimisation. It is the only design you can afford. Its ceiling is the cheap stage's
recall ({{eq:temporal-cascade}}). A moment that is never flagged is never seen.

**Audio is the easy modality precisely because it turns into text.**
{{eq:audio-front-end}}: transcribe it, and {{part:12}} applies unchanged. What it
throws away (prosody, speakers, non-speech events) is real, but usually does not
matter. That is why audio is the modality people most often over-engineer. Its
under-used gift is *timestamps*. The transcript tells you, for free, where the
interesting moments are. Yet almost no video pipeline uses it to choose frames.

That brings the part back to where it began. **Resolution is the budget.** It was
pixels in {{ch:mm-cv-fundamentals}}, patches in {{ch:mm-vit}}, visual tokens in
{{ch:mm-vlms}}, and here it is tokens *and* frames at once. Every design in this
part answers the same question in a different way: what is the unit of information,
and how many units can you afford?

## 21. Further Reading

- {{cite:tong2022videomae}} measures temporal redundancy. The 90–95% masking ratio
  is the number to remember. It explains both why video is cheap to learn from and
  why it is expensive to process.
- {{cite:ravi2024sam2}} covers streaming memory and mask propagation, which turned
  tracking into a segmentation prompt.
- {{cite:radford2022whisper}} covers the front-end that turns audio into a text
  problem. Note the 680,000 hours of training audio. This is the same lesson as
  {{cite:radford2021clip}} (lots of imperfect labels at large scale beat a few
  perfect ones), in a different modality.
- {{cite:wang2024qwen2vl}} shows how a general VLM handles video, and the
  resolution machinery it reuses.
- {{cite:kirillov2023sam}} covers the image-level segmentation that SAM 2 extends.
  {{cite:faysse2025colpali}} covers the retrieval end, developed in
  {{ch:mm-multimodal-rag}}.
