---
id: llm-prompt-lifecycle
number: 92
part: X
tier: full
status: draft
requires: [llm-inference, llm-decoding, llm-anatomy, nlp-subword,
           fm-instruction-tuning, mle-drift, py-engineering]
provides: [request-lifecycle, latency-budget, streaming, stop-conditions,
           detokenization-boundary, request-tracing, queueing, serving-path,
           latency-attribution]
citations: [brown2020, touvron2023llama, holtzman2020, liu2023lost,
            ouyang2022, dao2022flash, ji2023survey, radford2019]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Trace a request from start to finish. You will name every stage between the
   API call and the last byte sent back.
2. Pin an observed delay on a specific stage, rather than blaming "the model".
3. Explain why stop sequences can be missed, and how streaming systems avoid
   that.
4. Explain the *detokenization boundary* problem — the fact that token edges do
   not line up with character edges. You will see why streaming is not simply
   decoding each token.
5. Build a *latency budget* (a breakdown of where the waiting time goes) and
   find which stage dominates for a given workload.
6. Design request tracing that lets you reproduce a bad output someone reported.
7. Spot which stages sit outside the model and so are cheap to fix.

## 2. Why This Matters

**This chapter is the one you will actually use when something goes wrong.**
{{ch:llm-anatomy}} through {{ch:llm-inference}} built the pieces. This chapter
puts them together into the path a real request takes. That includes the parts
that are not the model at all: queueing, templating, batching, detokenization
and streaming.

**Most problems in production trace back to a stage that is not the model.**
Think of a prompt that stopped working after a release. Or an answer cut off in
the middle of a sentence. Or latency that doubled with no change to the model.
Or two identical calls that give different outputs. Every one of these has a
stage in this chapter that explains it. None of them needs you to look at the
model's weights.

**Latency is a budget, not a single number.** Once you can name eight stages,
you can measure eight numbers and find the one that moved. Teams without that
breakdown just say "the model is slow" and then tune the wrong thing.

**And this is where reproducibility is won or lost.** *Reproducibility* means
being able to recreate exactly what happened. A bad output reported by a user is
useless unless you also have the template version, the token IDs, the sampling
settings and the random seed. Deciding what to log is a design decision you make
here. It is much cheaper to make it before something goes wrong than after.

## 3. Prerequisites

You need {{ch:llm-inference}} for prefill, decode and the two latencies; this
chapter places them in context. You need {{ch:llm-decoding}} for the sampling
loop. {{ch:llm-anatomy}} covers the forward pass and {{tbl:not-in-the-model}}.
{{ch:nlp-subword}} covers tokenization and detokenization.
{{ch:fm-instruction-tuning}} covers the chat template. {{ch:mle-drift}} covers
monitoring. {{ch:py-engineering}} covers good practice for logging and tracing.

## 4. Intuitive Explanation

A user presses enter. About a second later, words start appearing. Here is
everything that happened in between.

**The request arrives** and is checked (validated). The server checks the
settings and assembles the conversation from the message history.

**The template is applied.** Role markers — labels such as "user" and
"assistant" — are wrapped around the messages ({{ch:fm-instruction-tuning}}).
This is a simple string operation. Yet a surprising number of bugs live here,
because the template must match the one used in training exactly.

**Tokenization.** The text is turned into integers ({{ch:nlp-subword}}). The
length is checked against the context limit. If the text is too long, something
gets cut off — and usually the wrong thing.

**Queueing.** The request waits for a free slot in a batch. On a busy server
this wait can be larger than everything else put together. And no measurement
taken inside the model can see it.

**Prefill.** The model processes all the prompt positions at once and fills the
KV cache ({{ch:llm-inference}}). The first token comes out.

**The decode loop.** One token per step: run the forward pass, sample a token
({{ch:llm-decoding}}), add it to the cache, check the stop conditions, and
repeat.

**Detokenization and streaming.** Tokens are turned back into text and sent to
the user bit by bit. This is harder than it sounds, because a token is not a
character, and a character is not a token.

**Stop conditions.** Generation ends on an end-of-sequence token, a length
limit, or a stop string. The last one is checked against *text*, not tokens —
and that is where things get interesting.

> NOTE: Exactly two of these eight stages involve the model. The other six are
> string handling, scheduling and I/O — and in the author's experience the
> majority of "the model is broken" reports resolve to one of the six.
>
> In plain words: when someone says the model is broken, the fault is usually
> in the plumbing around it.

**Why streaming is not just "decode each token".** Take the word `naïve`,
tokenized as `na`, `ï`, `ve`. Now suppose `ï` is itself split across two tokens
at the byte level. Byte-level BPE (a common tokenizer type) often does this for
non-ASCII characters — anything outside plain English letters, digits and
symbols. If you decode each token on its own, you get invalid UTF-8: broken
bytes that do not form a character. **The stream must wait (buffer) until the
bytes form valid characters.** The same problem hits stop sequences. A stop
string like `</answer>` might span three tokens, so checking one token at a time
misses it.

**The mental model:** a request is a pipeline of eight stages. Two of them are
the model. Latency is the sum over all eight. Where this picture breaks down:
the stages are not independent. Batching links queueing to throughput. Prefix
caching links templating to prefill. So improving one stage can shift another.

## 5. Formal Explanation

### 5.1 The stages

Each stage takes its own time, from the first to the eighth:

$$
\underbrace{\text{validate}}_{t_1}
\to \underbrace{\text{template}}_{t_2}
\to \underbrace{\text{tokenize}}_{t_3}
\to \underbrace{\text{queue}}_{t_4}
\to \underbrace{\text{prefill}}_{t_5}
\to \underbrace{\text{decode} \times n}_{t_6}
\to \underbrace{\text{detokenize}}_{t_7}
\to \underbrace{\text{transmit}}_{t_8}
$$ (eq:request-stages)

with

$$
\text{TTFT} = t_1 + t_2 + t_3 + t_4 + t_5 + t_7^{(1)} + t_8^{(1)}
$$ (eq:ttft-decomposed)

$$
\text{total} = \text{TTFT} + (n-1)\big(t_6^{\text{step}} + t_7 + t_8\big)
$$ (eq:total-latency)

In plain words: the time to first token adds up every stage up to the first
token, plus decoding and sending that first piece. The total time adds every
further token's decode, decoding and sending on top.

**Only $t_5$ and $t_6$ are the model.** Everything else is infrastructure.
{{sec:9-practical-example}} measures how much of a real budget that accounts
for.

### 5.2 The detokenization boundary

Let $\vec{y}$ be the generated token IDs and $\text{dec}$ the detokenizer (the
function that turns tokens back into text). The naive way to stream is to send
$\text{dec}(y_t)$ for each $t$. This is wrong, because

$$
\text{dec}(y_1 y_2) \neq \text{dec}(y_1) \,\|\, \text{dec}(y_2)
$$ (eq:detokenization-not-concatenative)

in general. Decoding two tokens together is not the same as decoding each one
and gluing the results. In maths language, detokenization is not a
*homomorphism* — it does not respect joining. Byte-level tokenizers
({{ch:nlp-subword}}) split characters that need several bytes across tokens. So
a single token can decode to an incomplete set of bytes.

**The correct algorithm** keeps a buffer:

$$
\text{emit}_t = \text{dec}(y_{1:t}) \setminus \text{dec}(y_{1:t-1})
$$ (eq:incremental-detokenization)

In words: decode the whole prefix so far, and send only the part that is new.
This is correct by design. It costs a full detokenization at every step. That
is cheap compared with a forward pass.

### 5.3 Stop conditions

There are three kinds, and they are checked in different spaces:

{#tbl:stop-conditions caption="Stop conditions and where each is evaluated. The third is the one that causes trouble, because it lives in text space while generation happens in token space."}

| Condition | Checked against | Reliable |
|---|---|---|
| EOS token | token ID | yes |
| Max tokens | count | yes |
| Stop string | **detokenized text** | needs buffering |

A stop string $s$ must be found in the *output text*. A token boundary does not
have to line up with the edges of $s$. So checking after each token needs all
the text so far:

$$
\text{stop at } t \iff s \subseteq \text{dec}(y_{1:t})
$$ (eq:stop-string)

> WARNING: If the stop string is detected only after emitting the token that
> completed it, part of the stop string has already been streamed to the user.
> Correct implementations **hold back** up to $|s|-1$ characters before emitting,
> which introduces a small latency and is the reason streamed output sometimes
> arrives in slightly uneven chunks.
>
> In plain words: the server keeps the last few characters back for a moment,
> just in case they turn out to be the start of the stop string.

### 5.4 Queueing

Let requests arrive at rate $\lambda$ (requests per second). Let the server
finish them at rate $\mu$. The *utilisation* is
$\rho = \lambda/\mu$ — the fraction of the time the server is busy. A standard
simple queue model, called M/M/1, gives the expected wait:

$$
\E[W] = \frac{\rho}{\mu(1-\rho)}
$$ (eq:queue-wait)

**The $(1-\rho)$ on the bottom is the part that matters in practice.** At
$\rho = 0.5$ (half busy), the wait equals one service time. At $\rho = 0.9$ it
is nine. At $\rho = 0.99$ it is ninety-nine. Latency does not get worse in a
straight line as load grows. It stays flat and then shoots straight up. That is
why a service that was fine yesterday can be unusable today after a modest rise
in traffic. Think of a motorway: traffic flows freely until it is nearly full,
and then a few extra cars cause a jam.

### 5.5 What must be logged

To make a generation reproducible, the record must contain:

- **Template version**, and the exact prompt string after the template was
  applied.
- **Token IDs**, not just the text. In practice, tokenization cannot always be
  reversed exactly across versions.
- **Model identity and version**, including any quantisation (storing weights
  with fewer bytes).
- **Sampling settings** and the random seed.
- **Stop conditions**, as they were configured.

**Text alone is not enough.** Two different token sequences can decode to the
same string ({{ch:nlp-subword}}), and the model saw tokens, not text.

## 6. Mathematical Foundation

### 6.1 Where the latency budget goes

Combine {{eq:ttft-decomposed}} with {{ch:llm-inference}}'s costs for each phase.
For a prompt of $T$ tokens and $n$ outputs at batch $B$:

$$
\text{TTFT} \approx t_{\text{fixed}}
 + \underbrace{\frac{2NTb^{-1}}{\text{FLOPS}\cdot\text{MFU}}}_{\text{prefill}}
 + \underbrace{\frac{B}{2\lambda}}_{\text{queue}}
$$ (eq:ttft-budget)

$$
\text{total} \approx \text{TTFT} + n\cdot\max\!\left(
 \frac{2NB}{\text{FLOPS}\cdot\text{MFU}},\ \frac{bN}{\text{bandwidth}}\right)
$$ (eq:total-budget)

**There are three regimes, and each needs a different fix.** A short prompt with
a long output: decode dominates, so batching and quantisation help. A long
prompt with a short output: prefill dominates, so shortening the prompt and
prefix caching help. High load: {{eq:queue-wait}} dominates, and only more
capacity helps.

$\square$

Finding out which regime you are in takes one measurement. That one measurement
then decides every later choice.

### 6.2 Why incremental detokenization is correct

Define $S_t = \text{dec}(y_{1:t})$, the text decoded from the first t tokens.
Detokenizers are *prefix-monotone*: adding a token never changes text that was
already decoded. So

$$
S_{t-1} \text{ is a prefix of } S_t
$$ (eq:prefix-monotone)

Therefore $S_t \setminus S_{t-1}$ — the part of $S_t$ beyond the length
$|S_{t-1}|$ — is well defined. And joining all the pieces you sent gives exactly
$S_n$, the full text.

$\square$

**This property is not automatic.** Some tokenizers apply normalisation (such
as tidying up spaces or accents) when decoding. That can break the property. If
it does, streaming bit by bit is truly impossible, and you must wait for the
whole output. This is one more reason {{ch:nlp-preprocessing}} insists on
tokenization that loses nothing and can be reversed. It is a requirement for
serving, not a matter of taste.

### 6.3 A worked latency budget

Take a 7B model, a 1,000-token prompt, a 300-token output and batch 32. The
device does $10^{15}$ FLOPS at 45% MFU (*model FLOPs utilisation* — the share of
the chip's peak speed you actually get) with 3 TB/s of memory bandwidth.

**Prefill:** $2\times 7\times10^9\times 1000 = 1.4\times10^{13}$ FLOPs. At
$4.5\times10^{14}$ effective FLOPS that takes **31 ms**.

**Decode per step:** reading memory takes
$2\times 7\times10^9 / 3\times10^{12} = 4.7$ ms. The compute at batch 32 is
$2\times7\times10^9\times32/4.5\times10^{14} = 1.0$ ms. The slower of the two
wins, so each step takes **4.7 ms**. 300 steps take **1.4 s**.

**Fixed overhead** — validation, templating, tokenization, detokenization and
the network — is usually 5–20 ms in total.

$$
\text{TTFT} \approx 31 + 15 + \text{queue},
\qquad
\text{total} \approx 1{,}450\ \text{ms} + \text{queue}
$$

**Decode is 97% of the total and prefill is 2%.** Yet TTFT — which the user
feels as responsiveness — is dominated by prefill and queueing. Neither of
those affects the total much. **The two metrics are controlled by different
terms.** That is why you must tune them separately.

## 7. Internal Mechanics

```mermaid {#fig:request-lifecycle caption="The full request path. Only the two shaded stages are the model; the other six are string handling, scheduling and I/O — and they are where most production incidents localise."}
graph TD
  A["HTTP request"] --> B["validate params<br/>assemble messages"]
  B --> C["apply chat template<br/>ch:fm-instruction-tuning"]
  C --> D["tokenize + length check<br/>ch:nlp-subword"]
  D --> E{"exceeds<br/>context?"}
  E -- yes --> F["truncate — usually<br/>the wrong thing"]
  E -- no --> G["queue for a batch slot"]
  F --> G
  G --> H["PREFILL"]
  H --> I["sample one token<br/>ch:llm-decoding"]
  I --> J["incremental detokenize<br/>eq:incremental-detokenization"]
  J --> K["stream chunk"]
  K --> L{"stop?"}
  L -- no --> M["DECODE step"]
  M --> I
  L -- yes --> N["finalise, log"]
  style H fill:#fde,stroke:#c69
  style M fill:#fde,stroke:#c69
```

**Where truncation goes wrong.** *Truncation* means cutting text off to make it
fit. The default in most systems drops text from the start of the conversation.
That removes the system prompt first — the part of the input that does most to
decide how the model behaves. A better policy drops the *oldest user/assistant
turns* while keeping the system prompt pinned in place. The best policy refuses
the request and tells the caller. Almost nobody does the third.

It is worth saying why the third is best. Truncation is the only stage in
{{eq:request-stages}} that **silently changes what was asked**. Every other
stage either works or fails where you can see it. A truncated request returns a
confident answer to a question the user did not ask. Nothing in the response
shows that this happened. That contrast — silent damage versus a loud failure —
is why an explicit error is the right default, even though it is the least
convenient one. It is the same argument {{ch:nlp-preprocessing}} made about
silent truncation in the tokenizer.

**Streaming chunks do not line up with tokens.** Because of
{{eq:incremental-detokenization}} and the stop-string holdback, one chunk may
hold the text of zero, one or several tokens. Client programs that assume one
chunk per token break. Client programs that assume chunks end at word
boundaries break even more often.

**Cancellation.** When a user closes the connection, generation should stop.
Often it does not. The request keeps holding a batch slot until it hits a stop
condition. On a busy system, abandoned generations eating up capacity are a
real, unglamorous cause of slow responses.

**Retries multiply cost without anyone seeing.** Suppose a client times out and
retries while its first request is still running. That doubles the load at the
exact moment the system is struggling. This is the worst case of
{{eq:queue-wait}}. Retry budgets (limits on how often clients may retry) and
cancellation are the same problem seen from two ends.

**Where the fixed overhead really is.** Tokenizing a long prompt takes
milliseconds. Templating takes microseconds. Turning a large response into JSON
(serialisation) can take longer than both. For short generations, fixed overhead
is the *majority* of total latency. That is why a "fast small model" often is
not fast in practice.

**Assembling message history is a stage nobody counts.** A chat request does
not arrive as one prompt. It arrives as a conversation. The server must fetch
earlier turns, apply any per-turn truncation, and package the result. When the
history lives in a database, this means a network round trip inside $t_1$. For
short conversations that trip can take longer than prefill. It also grows with
conversation length. So the two terms of {{eq:ttft-budget}} that depend on
length both grow together, and it is easy to confuse one with the other.

**Post-processing structured output belongs to $t_7$.** Sometimes a response
must be read as JSON and checked against a schema (a description of the
required shape) ({{ch:llm-structured-output}}). That work happens after
generation and before sending. For a large structured response, the parsing and
checking can take as long as several decode steps. And if the check *fails*,
the system retries — which is a whole new request, not a partial one. **So the
cost of breaking the schema is not the parsing. It is the whole generation,
done twice.**

**Multi-tenancy makes queueing uneven.** *Multi-tenancy* means many customers
(tenants) share one service. {{eq:queue-wait}} assumes a single queue. Real
services split queues by tenant, priority or expected length. A request's wait
then depends on which queue it landed in, not on how busy the whole system is.
That is why overall utilisation can look healthy while one tenant's p99 (the
slowest 1 in 100 requests) is terrible. It is also why the metric must be
reported per queue to mean anything.

## 8. Implementation

The first listing simulates the whole lifecycle, with the time taken by each
stage.

```python {tier=A name=request-lifecycle}
"""A request through all eight stages, with the latency budget attributed."""

N_PARAMS = 7e9
BYTES, DEVICE_FLOPS, BANDWIDTH, MFU = 2, 1e15, 3e12, 0.45

FIXED_MS = dict(validate=0.3, template=0.05, tokenize=1.2,
                detokenize_per_token=0.02, network_per_chunk=0.4)


def prefill_ms(prompt_tokens, batch=1):
    flops = 2 * N_PARAMS * prompt_tokens * batch
    return max(flops / (DEVICE_FLOPS * MFU),
               BYTES * N_PARAMS / BANDWIDTH) * 1000


def decode_step_ms(batch):
    return max(2 * N_PARAMS * batch / (DEVICE_FLOPS * MFU),
               BYTES * N_PARAMS / BANDWIDTH) * 1000


def queue_ms(batch, arrival_rate):
    """Time to assemble a batch — equation (eq:ttft-budget)'s queue term."""
    return (batch / arrival_rate) * 1000 / 2


def budget(prompt, output, batch, arrival_rate):
    stages = {}
    stages["validate"] = FIXED_MS["validate"]
    stages["template"] = FIXED_MS["template"]
    stages["tokenize"] = FIXED_MS["tokenize"]
    stages["queue"] = queue_ms(batch, arrival_rate)
    stages["prefill"] = prefill_ms(prompt, batch)
    stages["decode"] = decode_step_ms(batch) * output
    stages["detokenize"] = FIXED_MS["detokenize_per_token"] * output
    stages["transmit"] = FIXED_MS["network_per_chunk"] * output
    return stages


WORKLOADS = {
    "chat (short in, long out)":   dict(prompt=200,   output=600, batch=32),
    "RAG (long in, short out)":    dict(prompt=8000,  output=150, batch=32),
    "classification (short both)": dict(prompt=300,   output=5,   batch=64),
    "doc analysis (long both)":    dict(prompt=20000, output=800, batch=8),
}
ARRIVAL = 40.0

for name, w in WORKLOADS.items():
    s = budget(arrival_rate=ARRIVAL, **w)
    total = sum(s.values())
    ttft = (s["validate"] + s["template"] + s["tokenize"] + s["queue"]
            + s["prefill"] + FIXED_MS["detokenize_per_token"]
            + FIXED_MS["network_per_chunk"])
    print(f"\n{name}  (prompt {w['prompt']:,}, output {w['output']}, "
          f"batch {w['batch']})")
    print(f"{'  stage':<16} {'ms':>10} {'share':>8}")
    for stage, ms in sorted(s.items(), key=lambda kv: -kv[1]):
        print(f"  {stage:<14} {ms:>10.1f} {ms / total:>7.1%}")
    print(f"  {'TOTAL':<14} {total:>10.1f}")
    print(f"  {'TTFT':<14} {ttft:>10.1f}  "
          f"({'prefill-dominated' if s['prefill'] > s['queue'] else 'queue-dominated'})")
    model_ms = s["prefill"] + s["decode"]
    print(f"  model stages are {model_ms / total:.0%} of total latency")

print("""
The share columns differ enormously across workloads, and so does the right
optimisation. Chat is decode-dominated — batch harder, quantise. RAG is
prefill-dominated — shorten the prompt, cache the prefix. Classification is
dominated by FIXED OVERHEAD, where the model is a minority of the time and a
faster model buys almost nothing.

That last case is the one teams get wrong most often: for very short generations
the tokenizer, the network and the serialisation cost more than the forward
passes do.""")
```

Next comes the streaming problem that looks trivial and is not:

```python {tier=A name=incremental-detokenization}
"""Why streaming cannot decode tokens independently."""

# A byte-level tokenizer, as in ch:nlp-subword. Multi-byte characters are
# routinely split across tokens, so a single token may not be valid UTF-8.
VOCAB = {
    0: b"The ", 1: b"na", 2: b"\xc3", 3: b"\xaf", 4: b"ve ",
    5: b"caf", 6: b"\xc3\xa9", 7: b" is ", 8: b"clos", 9: b"ed",
    10: b"</ans", 11: b"wer>",
}


def decode_bytes(ids):
    return b"".join(VOCAB[i] for i in ids)


TOKENS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

print("Naive: decode each token independently\n")
print(f"{'token':>6} {'bytes':>12} {'decodes?':>10}  emitted")
naive_out = []
for t in TOKENS:
    raw = VOCAB[t]
    try:
        text = raw.decode("utf-8")
        ok = "yes"
    except UnicodeDecodeError:
        text = "<INVALID>"
        ok = "NO"
    naive_out.append(text)
    print(f"{t:>6} {str(raw):>12} {ok:>10}  {text!r}")

print(f"\nnaive concatenation: {''.join(naive_out)!r}")
print(f"correct full decode: {decode_bytes(TOKENS).decode('utf-8')!r}")
print("Tokens 2 and 3 are the two halves of 'ï'. Neither is valid UTF-8 alone.")


def stream_incremental(ids):
    """Equation (eq:incremental-detokenization): decode the prefix, emit the
    difference. Correct by construction, and it handles split characters
    because an incomplete prefix simply decodes to less text."""
    emitted, chunks = "", []
    for i in range(1, len(ids) + 1):
        raw = decode_bytes(ids[:i])
        # An incomplete multi-byte sequence at the end: back off until valid.
        for cut in range(len(raw), max(len(raw) - 4, -1), -1):
            try:
                text = raw[:cut].decode("utf-8")
                break
            except UnicodeDecodeError:
                continue
        else:
            text = ""
        new = text[len(emitted):]
        chunks.append(new)
        emitted = text
    return chunks, emitted


chunks, final = stream_incremental(TOKENS)
print(f"\nincremental streaming:")
print(f"{'step':>6} {'chunk emitted':>18}")
for i, c in enumerate(chunks):
    print(f"{i:>6} {c!r:>18}")
print(f"\nconcatenated: {''.join(chunks)!r}")
assert "".join(chunks) == decode_bytes(TOKENS).decode("utf-8")
print("Matches the full decode exactly. Note step 2 emitted NOTHING — the "
      "buffer held the incomplete character until step 3 completed it.")

# Stop strings live in TEXT space, not token space.
STOP = "</answer>"
full = TOKENS + [10, 11]
print(f"\nstop string {STOP!r} spans tokens {[10, 11]}: "
      f"{VOCAB[10]!r} + {VOCAB[11]!r}")
found_token_wise = any(STOP.encode() in VOCAB[t] for t in full)
found_text_wise = STOP in decode_bytes(full).decode("utf-8")
print(f"  detectable token-by-token : {found_token_wise}")
print(f"  detectable in decoded text: {found_text_wise}")
assert not found_token_wise and found_text_wise

print("""
This is why stop sequences must be checked against accumulated TEXT
(eq:stop-string) and why a streaming implementation must hold back up to
len(stop)-1 characters before emitting: otherwise the first half of the stop
string reaches the user before the second half reveals what it was.

Both problems have the same root — a token is not a character — and both are
invisible in ASCII-only testing, which is why they reach production.""")
```

And finally the queueing behaviour that makes load a cliff rather than a slope:

```python {tier=A name=queueing-cliff}
"""Latency against utilisation: flat, then vertical. Equation (eq:queue-wait)."""

SERVICE_MS = 250.0            # mean time to serve one request
mu = 1000.0 / SERVICE_MS      # requests per second, one server


def wait_ms(rho):
    """M/M/1 expected wait — equation (eq:queue-wait)."""
    if rho >= 1.0:
        return float("inf")
    return (rho / (mu * (1 - rho))) * 1000


print(f"service time {SERVICE_MS:.0f} ms, capacity {mu:.1f} req/s\n")
print(f"{'utilisation':>12} {'arrivals/s':>12} {'queue wait':>13} "
      f"{'total latency':>15} {'vs unloaded':>13}")
baseline = SERVICE_MS
for rho in (0.1, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    w = wait_ms(rho)
    total = w + SERVICE_MS
    print(f"{rho:>12.0%} {rho * mu:>12.2f} {w:>12.1f}m {total:>14.1f}m "
          f"{total / baseline:>12.1f}x")

print("""
Read the last column. Between 10% and 70% utilisation, latency roughly doubles —
a change most monitoring would not flag. Between 90% and 99% it grows tenfold.

The practical consequence is that a service running comfortably at 70% has far
less headroom than it appears: a 30% traffic increase takes it to 91% and
quadruples its latency. Capacity planning on MEAN utilisation systematically
under-provisions, because the cost of being wrong is not linear.""")

# What a retry storm does, which is the same equation read backwards.
print(f"\n{'scenario':<30} {'utilisation':>12} {'wait':>14} {'status':>12}")
base_rho = 0.80
for label, multiplier in [("steady state", 1.00),
                          ("5% of clients retry once", 1.05),
                          ("15% retry once", 1.15),
                          ("25% retry once", 1.25),
                          ("all clients retry once", 2.00)]:
    rho = base_rho * multiplier
    if rho >= 1.0:
        print(f"{label:<30} {rho:>11.0%} {'unbounded':>14} "
              f"{'SATURATED':>12}")
    else:
        print(f"{label:<30} {rho:>11.0%} {wait_ms(rho):>13.0f}m "
              f"{'degraded' if rho > 0.9 else 'ok':>12}")

print("""
Starting from a healthy 80%, a 25% retry rate saturates the system entirely —
utilisation passes 1.0, the queue grows without bound, and the service is down
rather than slow. A 15% retry rate does not saturate it and still multiplies the
wait several times over.

Retries are the mechanism by which a slow service becomes an unavailable one,
and the feedback is vicious: slowness causes timeouts, timeouts cause retries,
retries cause slowness. The fix is a retry budget plus cancellation — a client
that gives up must actually free the batch slot, which requires the server to
notice the disconnection rather than generating into a closed socket.""")
```

## 9. Practical Example

A team's assistant "got slower" after a release. Nothing about the model
changed. The complaint is real: p95 latency (the time within which 95 out of 100
requests finish) doubled. The cause is in a stage nobody thought to measure.

```python {tier=A name=latency-regression-triage}
"""Attributing a latency regression to a stage rather than to the model."""

BEFORE = dict(validate=0.3, template=0.05, tokenize=1.2, queue=180.0,
              prefill=42.0, decode=1180.0, detokenize=6.0, transmit=120.0)
AFTER = dict(validate=0.3, template=0.05, tokenize=1.2, queue=930.0,
             prefill=61.0, decode=1180.0, detokenize=6.0, transmit=120.0)

MODEL_STAGES = {"prefill", "decode"}

print(f"{'stage':<14} {'before':>10} {'after':>10} {'delta':>10} "
       f"{'share of regression':>21}")
total_delta = sum(AFTER.values()) - sum(BEFORE.values())
for stage in BEFORE:
    d = AFTER[stage] - BEFORE[stage]
    share = d / total_delta if total_delta else 0
    flag = "  <- MODEL" if stage in MODEL_STAGES and abs(d) > 1 else ""
    print(f"{stage:<14} {BEFORE[stage]:>9.1f}m {AFTER[stage]:>9.1f}m "
          f"{d:>+9.1f}m {share:>20.0%}{flag}")

print(f"\n{'TOTAL':<14} {sum(BEFORE.values()):>9.1f}m "
      f"{sum(AFTER.values()):>9.1f}m {total_delta:>+9.1f}m")

model_delta = sum(AFTER[s] - BEFORE[s] for s in MODEL_STAGES)
print(f"\nregression attributable to the MODEL stages : "
      f"{model_delta:+.1f} ms ({model_delta / total_delta:.0%})")
print(f"regression attributable to QUEUEING          : "
      f"{AFTER['queue'] - BEFORE['queue']:+.1f} ms "
      f"({(AFTER['queue'] - BEFORE['queue']) / total_delta:.0%})")

# Why did queueing move? Equation (eq:queue-wait) run backwards.
SERVICE_MS = 1400.0
mu = 1000.0 / SERVICE_MS


def rho_from_wait(w_ms):
    """Invert eq:queue-wait to recover the utilisation implied by a wait."""
    w = w_ms / 1000.0
    return (w * mu) / (1 + w * mu)


r_before, r_after = rho_from_wait(BEFORE["queue"]), rho_from_wait(AFTER["queue"])
print(f"\nimplied utilisation before : {r_before:.1%}")
print(f"implied utilisation after  : {r_after:.1%}")
print(f"implied traffic increase   : {r_after / r_before - 1:+.0%}")

print("""
The model stages account for 2% of the regression. Ninety-eight per cent is
queueing, and inverting equation (eq:queue-wait) says the utilisation moved from
about 20% to about 40% — a doubling of traffic, not a slowdown.

The release did not make anything slower. It made the product more popular, and
equation (eq:queue-wait)'s non-linearity turned a traffic increase into a latency
regression. The fix is capacity, and no amount of model optimisation would have
helped.

Note also the prefill delta of +19 ms, which is real and is 2% of the problem.
A team without stage-level timing would have found it, believed it, and spent a
sprint on prompt compression.""")
```

> PRODUCTION TIP: Instrument all eight stages of {{eq:request-stages}} from the
> first day. The decomposition costs almost nothing to add and is the difference
> between attributing a regression in an hour and arguing about it for a week.
>
> In plain words: put a timer on every stage from day one. It is cheap, and it
> turns a week of guessing into an hour of reading numbers.

## 10. Production Considerations

**Time every stage.** {{eq:request-stages}} needs only eight timers. Without
them you cannot tell where a slowdown came from, and the model gets blamed by
default.

**Pin the system prompt so it is never truncated.** Dropping from the start
removes the part of the input that most shapes the model's behaviour.

**Implement cancellation properly.** An abandoned generation holding a batch
slot wastes capacity at exactly the moment it is scarce.

**Set retry budgets.** `queueing-cliff` shows how quickly retries turn a slow
service into one that is down.

**Log token IDs, not just text.** Two token sequences can give the same string,
and the model saw tokens ({{sec:5-formal-explanation}}).

**Alert on utilisation, not latency.** Because of {{eq:queue-wait}}, latency is
a *lagging* indicator — it moves late. By the time it moves, you are already on
the steep part of the curve.

**What to monitor:** p50/p95/p99 for each stage, utilisation, queue depth (how
many requests are waiting), truncation rate, cancellation rate and retry rate.
Utilisation and queue depth are the *leading* indicators — they warn you early.
Everything else only confirms the problem afterwards.

## 11. Common Mistakes

**Beginners:**

*Decoding tokens one by one when streaming.*
{{eq:detokenization-not-concatenative}} — this produces invalid UTF-8 on any
non-ASCII text.

*Checking stop strings against tokens.* Stop strings live in text space
({{eq:stop-string}}).

*Measuring "latency" as one number.* {{eq:ttft-decomposed}} and
{{eq:total-latency}} are controlled by different terms.

**Experienced practitioners:**

*Truncating from the start.* It removes the system prompt.

*Planning capacity on average utilisation.* `queueing-cliff` shows the spare
room at 70% is much smaller than it looks.

*Not implementing cancellation.* You cannot see the problem until the system is
busy. By then it is a large share of wasted capacity.

*Logging text without token IDs or sampling settings.* The report then cannot be
reproduced. You find this out exactly when it matters.

*Blaming the model for slowdowns by default.*
`latency-regression-triage` shows the model causing just 2% of a doubling.

*Reporting overall utilisation on a system with several queues.* It can look
healthy while one queue is full, because {{eq:queue-wait}} applies to each queue
separately.

## 12. Failure Modes

**Truncated system prompt.** *Symptom:* the model ignores its instructions, more
often in longer conversations. *Detection:* log the truncation rate.

**Split stop sequence.** *Symptom:* generation runs past its stop condition,
now and then, depending on how the text was tokenized. *Detection:* the
text-space check in {{eq:stop-string}}.

**Invalid UTF-8 in the stream.** *Symptom:* replacement characters (the "?" in a
box), only for users writing in non-ASCII text. *Detection:* the assertion in
`incremental-detokenization`, run against a non-ASCII collection of text.

**Queueing collapse.** *Symptom:* latency is fine, then catastrophic, after a
small rise in traffic. *Cause:* {{eq:queue-wait}}. *Detection:* watch
utilisation, not latency.

**Retry amplification.** *Symptom:* a slow period turns into an outage.
*Detection:* track the retry rate as a metric.

**Abandoned generations.** *Symptom:* real capacity is below what the
arithmetic predicts. *Detection:* compare active batch slots with active client
connections.

**Template drift between deploys.** *Symptom:* quality changes with no change to
the model. {{ch:fm-instruction-tuning}}'s golden-string check (comparing the
rendered template against a saved known-good copy) is the defence.

## 13. Alternatives

{#tbl:serving-patterns caption="Request-handling patterns. The choice is mostly determined by whether the caller is a human waiting, and it changes which term of eq:total-latency matters."}

| Pattern | TTFT matters | Throughput matters | Where used |
|---|---|---|---|
| Synchronous, non-streaming | somewhat | somewhat | classification, extraction |
| Synchronous, streaming | **critically** | somewhat | chat |
| Asynchronous with polling | no | **critically** | long documents |
| Batch / offline | no | **critically** | bulk processing |
| Speculative streaming | critically | somewhat | latency-sensitive chat |

**What really differs.** The first two return the same result. They differ only
in how it is delivered. Streaming does not make generation faster. It breaks the
*wait* into smaller visible pieces. That is a change to user experience, not to
performance. The asynchronous patterns give up TTFT completely. In exchange they
can batch aggressively and reach throughput the synchronous patterns cannot.

**Choosing mostly comes down to one question**: is a human waiting? If yes, TTFT
dominates and batch sizes stay small. If no, batch as hard as memory allows.

## 14. Evaluation

**Is the pipeline correct?**

1. **Round-trip streaming:** the joined chunks equal the full decode, on a
   collection of text that includes non-ASCII characters. This is the assertion
   in `incremental-detokenization`.
2. **Stop sequences are detected** even when split across token boundaries.
3. **The truncation policy is checked:** over-length input drops the part you
   intended.
4. **Cancellation frees the slot.** You can measure this as batch occupancy
   after a disconnect.

**Is the latency acceptable?** Measure each stage at p50 and p99, on a realistic
spread of prompt lengths. Report TTFT and total time separately.

**Can a bad output be reproduced?** Take a logged generation and re-run it from
the log alone. If you cannot, the log is missing something. Finding that out in
the middle of an incident is expensive.

## 15. Advanced Concepts

**Speculative streaming.** {{maturity:EMERGING}} This sends draft tokens before
they are verified, then corrects them. It improves how fast the system feels,
but the user may see text that is later taken back. That is a user-experience
decision as much as a technical one.

**Prompt compression.** {{maturity:EMERGING}} This shortens the prompt while
keeping its effect. It attacks the prefill term of {{eq:ttft-budget}} directly.
It is most valuable for RAG (retrieval-augmented generation), where
`request-lifecycle` shows prefill dominating.

**Priority scheduling.** {{maturity:ESTABLISHED}} This uses separate queues by
expected generation length, so short requests are not stuck behind long ones.
That kind of blocking (head-of-line blocking) is the single largest cause of
p99 latency in simple schedulers.

**Admission control.** {{maturity:ESTABLISHED}} This rejects requests when
{{eq:queue-wait}} predicts an unacceptable wait, instead of accepting them and
timing out. It feels backwards but it is right: a fast "no" is more useful than
a slow failure.

**Request coalescing.** {{maturity:EMERGING}} This spots identical requests that
are running at the same time and serves one result to several callers. It works
well where prompts repeat, and it interacts with prefix caching. Note that it is
only sound for deterministic decoding (where the same input always gives the
same output). Two callers sampling at $T>0$ have not asked for the same answer,
and should not receive one.

**Backpressure and load shedding.** {{maturity:ESTABLISHED}} This means telling
the senders upstream to slow down, rather than accepting work that will time
out. The difference from admission control is where the decision is made.
Admission control rejects at the server. Backpressure asks the client not to
send. Both beat the default, which is to accept everything and fail slowly.
{{eq:queue-wait}} is why the default is so bad: accepting one more request past
saturation slows down every request already waiting.

**Latency-aware routing.** {{maturity:EMERGING}} This sends a request to
whichever copy of the server (replica) has the shortest queue, instead of taking
turns (round-robin). The gain is largest exactly where {{eq:queue-wait}} is
steepest. So it helps most when the system is already in trouble — and least
during the testing that would have justified building it. That mismatch, between
where a technique helps and where it is easy to test, comes up again and again
in serving work.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:llm-inference}}'s prefill and decode are stages $t_5$ and
$t_6$ of {{eq:request-stages}}. Its two latencies are {{eq:ttft-decomposed}}
and {{eq:total-latency}}. {{ch:llm-decoding}}'s sampling loop is the inner loop
of {{fig:request-lifecycle}}. {{ch:nlp-subword}}'s demand that tokenization lose
nothing becomes {{eq:prefix-monotone}}; without it, streaming is impossible.
{{ch:fm-instruction-tuning}}'s template is stage $t_2$, and its golden-string
check is the defence against drift. {{ch:llm-anatomy}}'s
{{tbl:not-in-the-model}} is what makes it possible to pin delays on single
stages.

**Forwards.** {{ch:llm-prompting}} works on the string built at stage $t_2$.
{{ch:llm-structured-output}} adds a constraint inside the decode loop.
{{ch:llm-function-calling}} wraps the whole lifecycle inside a dispatch loop.
{{part:23}} builds the scheduler, and {{part:24}} takes up the tracing and
monitoring this chapter specifies.

## 17. Exercises

**Beginner**

1. List the eight stages of {{eq:request-stages}}. Mark which ones involve the
   model.
2. Why can't a streaming system decode each token on its own?
3. What gets cut off by default at the context limit? Why is that the worst
   choice?

**Intermediate**

4. Using {{eq:queue-wait}}, compute the expected wait at 80% and 95%
   utilisation for a 500 ms service time.
5. For a 200-token prompt and a 1,000-token output, which stage dominates total
   latency? Which dominates TTFT?
6. Explain why a stop string may need up to $|s|-1$ characters held back.

**Advanced**

7. Prove that {{eq:prefix-monotone}} is necessary for streaming bit by bit. Give
   a tokenizer design that breaks it.
8. Work out the traffic increase implied by an observed change in queue wait,
   as `latency-regression-triage` does.
9. Design an admission-control policy from {{eq:queue-wait}}. Say what it
   optimises.

**Implementation**

10. Extend `incremental-detokenization` with the stop-string holdback. Verify
    that no partial stop string is ever sent.
11. Simulate priority scheduling. Measure p99 TTFT against a first-in,
    first-out (FIFO) baseline on a workload of mixed lengths.
12. Build the reproducibility log from {{sec:5-formal-explanation}}. Write a
    replay tool that recreates an output from the log alone.
13. Simulate retry amplification: a client with a timeout and a retry policy,
    against a server near capacity. Find the timeout at which the system
    collapses.

**Reasoning**

14. Your p99 latency doubled and p50 did not move. What does that pattern
    suggest? Which stage would you look at first?
15. Explain why streaming does not make generation faster, but does make
    products feel faster.

## 18. Interview Questions

**Beginner**

1. Walk through what happens between an API call and the first word appearing.
2. What is streaming, and why is it not just returning tokens?
3. What are the three kinds of stop condition?

**Intermediate**

4. Why does latency get worse non-linearly as load grows?
5. How would you pin a latency regression on a single stage?
6. What must be logged for a generation to be reproducible?

**Senior**

7. Latency doubled after a release with no model change. Diagnose it.
8. Design the truncation policy for a chat product. Justify each choice.
9. When is admission control the right response to load?

**Systems**

10. Design tracing for an LLM service. Which spans (timed sections), and which
    attributes?
11. How do cancellation and retry budgets interact? What happens without
    either?

## 19. Research Questions

**How much latency is outside the model in practice?** `request-lifecycle`
estimates it for each workload from a cost model. Measure it on real systems
across workload types. If the fixed overhead for short generations is as large
as the model suggests, a lot of effort spent speeding up models is aimed at the
wrong target.

**What is the best truncation policy?** Dropping the start, dropping the middle,
or summarising — each loses something different. The choice also interacts with
{{cite:liu2023lost}}'s position effects. Measure the final answer quality under
each policy on real conversations.

**Can you optimise how fast a system *feels* directly?** TTFT and ITL are
stand-ins for what a user experiences. Is smooth, slow streaming better than
bursty, fast streaming for the same total time? That is a human question you
can measure. Engineering teams usually just assume the answer.

**What does cancellation actually recover?** People widely assume abandoned
generations waste a lot of capacity, but rarely measure it. On a production
system, time the gap between a disconnect and the slot being freed, and put a
number on it.

## 20. Chapter Summary

A request passes through eight stages {{eq:request-stages}}, and **exactly two
of them are the model.** The other six — validation, templating, tokenization,
queueing, detokenization and transmission — are string handling, scheduling and
I/O. They are where most production problems turn out to be.

**Latency is two numbers controlled by different terms.** TTFT
{{eq:ttft-decomposed}} is dominated by prefill and queueing. Total latency
{{eq:total-latency}} is dominated by decode. A workload can be 97% decode by
total time while its feel of responsiveness is set entirely by prefill. And
`request-lifecycle` shows a short-generation workload where the *model* takes a
minority of the time, so a faster model buys almost nothing.

**Streaming is not decoding each token.** Detokenization does not work piece by
piece {{eq:detokenization-not-concatenative}}. Byte-level tokenizers split
multi-byte characters across tokens, so a single token need not be valid UTF-8.
The correct algorithm decodes the whole prefix and sends the difference
{{eq:incremental-detokenization}}. This works because detokenizers are
prefix-monotone {{eq:prefix-monotone}}. Stop strings have the same root problem.
They live in text space {{eq:stop-string}}, may span token boundaries, and need
you to hold back up to $|s|-1$ characters before sending.

**Load is a cliff, not a slope.** The $(1-\rho)$ on the bottom of
{{eq:queue-wait}} means latency stays flat up to about 70% utilisation and
shoots up after 90%. So a service that seems comfortable has far less spare room
than it looks. And retries are what turn "slow" into "down".

Finally, the habit of pinning blame on the right stage — the reason this chapter
exists. `latency-regression-triage` works through a case where latency doubled
after a release. The model stages account for only **2%** of it. Running
{{eq:queue-wait}} backwards shows the real cause: the release made the product
more popular. A team without per-stage timing would have found the real +19 ms
prefill change, believed it was the cause, and spent a sprint fixing the wrong
thing.

## 21. Further Reading

No single paper covers this chapter, and that itself tells you something.
**The request lifecycle is engineering folklore that nobody has written down
carefully.** Most of what is out there is vendor documentation for one
particular system.

{{cite:dao2022flash}} and the serving literature of {{part:23}} cover stages
$t_5$ and $t_6$ properly. For everything else, the best sources are the source
code of open serving systems. Reading a scheduler's admission and batching code
teaches you more than any description of it, and the code is short enough to
read in an afternoon.

{{cite:liu2023lost}} matters for the truncation question in
{{sec:7-internal-mechanics}}. What you drop matters, and so does where the
remaining text sits in the window.

Standard queueing-theory textbooks cover {{eq:queue-wait}} and its assumptions.
The M/M/1 model is a poor fit for LLM serving: service times vary a lot, and
batching breaks the assumption that requests are independent. So trust it for
the *shape* of the curve, not for its exact values.

**Where to go next:** {{ch:llm-prompting}} takes stage $t_2$ seriously. It looks
at what goes into the prompt string, what the evidence for each technique really
is, and which widely repeated advice has never been tested.
