---
id: part-10-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about two hours.
It shows you which chapters to re-read. The assignment asks you to build a
*serving harness* — the software that wraps a model and runs it for users — not
a model. That is on purpose. Everything this part is about lives *around* the
model, and building that wrapper yourself is the only way to see it clearly. The
challenge is open-ended. The interview section lists what to practise saying out
loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**The mechanism**

1. Follow a single token through {{eq:embed-step}}, {{eq:attn-sublayer}},
   {{eq:ffn-sublayer}}, {{eq:final-norm}}, and {{eq:unembed-step}}. The
   *residual stream* is the running vector each token carries through the
   layers. At which step does it first hold information from another position
   in the text?
2. {{eq:total-params}} and {{eq:block-params}} split the model's parameters by
   component. For a 7B model (seven billion parameters), roughly what fraction
   sits in attention and what fraction sits in the FFN (the feed-forward
   network inside each layer)? Why does that ratio matter for *quantization* —
   storing the weights with fewer bits?
3. *Weight tying* ({{cite:press2017tying}}) means using the same matrix for the
   input embedding and the output layer. Explain why it saves almost nothing in
   parameters for a large model but a lot for a small one.
4. State {{eq:cross-entropy-decomposition}}. Which of its terms can training
   reduce? Which one is fixed by the data itself?
5. After an hour of training, a model's loss equals $\log |V|$. That is the
   loss of a model that guesses uniformly over the whole vocabulary. Name the two
   most likely causes. Then name the single measurement that tells them apart.
6. Per-token loss and perplexity are monotone transforms of each other: when
   one goes up, the other goes up too. Even so, why is per-token loss the better
   number to watch while training?

**Decoding**

7. Derive {{eq:entropy-temperature-derivative}}. Use it to explain why
   temperature 0.7 is not "70% as random as" temperature 1.0.
8. Compare {{eq:top-k}} and {{eq:top-p}} on a peaked distribution (one token is
   far more likely than the rest) and on a flat one (many tokens are about
   equally likely). Which failure does each method avoid that the other does
   not?
9. {{eq:length-normalised-score}} exists because {{eq:beam-search}} has a bias.
   State the bias exactly. Then explain why length normalisation is a
   heuristic (a rule of thumb that tends to help) rather than a true correction.
10. Describe the case where beam search is strictly worse than greedy decoding
    (always taking the single most likely token). Say what property of the
    search space causes it.
11. Why does {{eq:repetition-feedback}} make degeneration — the model getting
    stuck repeating itself — feed on itself? And why does {{cite:holtzman2020}}
    argue that sampling fixes it, rather than a better search?

**Inference and cost**

12. State {{eq:arithmetic-intensity-phases}}. With a batch size of 1, most of a
    GPU sits idle during decode. Explain why using that equation, not just by
    saying "underutilisation".
13. Break a p95 latency target into parts using {{eq:ttft-decomposed}} and
    {{eq:total-latency}}. (The p95 is the time that 95 out of 100 requests beat.)
    Which term gets better when you add GPUs, and which gets worse?
14. {{eq:max-concurrency}} limits how many requests can run at once by the size
    of the KV cache, not by compute. Work out that limit for a 70B model with
    80GB of memory and an 8k context. Then say what MQA ({{cite:shazeer2019mqa}})
    changes about it.
15. Explain why {{eq:queue-wait}} means one system at 80% utilisation has a
    worse tail (worse slowest requests) than two systems at 40% each.

**Prompting and structure**

16. {{eq:prompt-conditioning}} says a prompt is conditioning, not instruction.
    In plain words: the prompt changes which continuations are likely; it does
    not give orders. Name one observed behaviour that the "instruction" view
    predicts wrongly.
17. {{cite:min2022}} found that you can shuffle the *labels* in the example
    demonstrations with little loss in accuracy. Say what that implies about
    {{eq:demonstration-content}}, and what it does *not* imply.
18. Explain {{eq:self-consistency-condition}}. Suppose you sample $k$ chains of
    reasoning and take the majority answer. Under what condition does that beat
    one greedy chain? When does it reliably fail?
19. Suppose you tune a prompt on twenty examples. Why does
    {{eq:prompt-selection-bias}} mean it is likely to do worse in production than
    a simpler prompt you never tuned?
20. Tell prompted JSON apart from *constrained decoding* using
    {{eq:constrained-distribution}} and {{eq:valid-token-set}}. Which one can
    report a validity *rate*, and which one cannot?
21. {{eq:constraint-cost}} shows that constrained decoding can cost you quality.
    Explain how forcing a schema can make the content itself worse.
22. In {{eq:tool-call}} and {{eq:dispatch-loop}}, name every step the model
    performs and every step it does not. Where does the trust boundary — the
    line between text the model writes and actions your code takes — sit?
23. {{eq:tool-chain-success}} compounds: each call's chance of success
    multiplies with the next. If each call works 92% of the time, how many
    calls can you chain before end-to-end success falls below one half?

**Failure**

24. List the categories in {{eq:hallucination-taxonomy}}. Give one mitigation
    that works for exactly one of them.
25. Explain {{eq:grounded-not-true}}. Why can you measure groundedness
    ({{eq:groundedness}}) — whether the answer is backed by the given sources —
    when you cannot measure truth? What does that gain you?
26. {{eq:ece}} defines calibration error: the gap between how sure a model says
    it is and how often it is right. Why does
    {{eq:alignment-confidence-shift}} predict that RLHF makes it worse? What
    does {{cite:kadavath2022}} observe about the base model?
27. Read {{eq:risk-coverage}}. A system abstains (refuses to answer) on 44% of
    queries to reach 95% precision. Under what business condition is that a
    good trade? Under what condition is it worthless?
28. {{cite:liu2023lost}} reports the U-shape ({{eq:u-shape}}): models use facts
    at the start and end of a long context better than facts in the middle.
    State what {{eq:multi-fact-degradation}} adds that the single-needle result
    misses.
29. {{eq:usable-context}} separates the advertised context length from the
    usable one. Design the measurement that finds the usable number for a given
    model.
30. {{eq:cascade-cost}} contains a $c_1$ that you always pay, whatever happens.
    Derive {{eq:cascade-breakeven}}. Then state the escalation rate above which
    a cascade loses to always using the large model, when the large model costs
    3× as much.

## Practical assignment: a serving harness with a cost model

Build the loop, not the model. Use any small causal LM (a model that predicts
the next token from the ones before it) that you can run on your own machine.
If you have no GPU, use the toy transformer from {{ch:llm-anatomy}}. The point
is the harness. A weak model actually makes the failure modes easier to see.

**Required components.**

1. **A decode loop** that offers greedy, temperature, top-$k$, top-$p$, and
   beam search behind one interface. It must also do incremental
   detokenization correctly ({{eq:incremental-detokenization}}) — turning tokens
   back into text as they arrive — and handle stop strings
   ({{eq:stop-string}}). These last two are where real harnesses have bugs.
2. **A KV cache** with clear memory accounting. For each request it reports the
   bytes held ({{eq:phase-bytes}}) and the resulting limit on how many requests
   can run at once ({{eq:max-concurrency}}).
3. **Constrained decoding** for a JSON schema of your choice, done by logit
   masking. Report the validity rate of the prompted baseline and of the
   constrained path. The constrained number must be exactly 1.000. If it is
   not, your mask is wrong.
4. **A tool-calling dispatch loop** ({{eq:dispatch-loop}}) with at least two
   tools, a limit on how deep calls can nest, and clear handling of a tool that
   returns an error.
5. **An abstention policy** that uses a confidence signal of your choice. Plot
   the full risk–coverage curve ({{eq:risk-coverage}}) rather than reporting a
   single threshold.
6. **A two-model cascade** ({{eq:cascade-cost}}): a cheap model answers first
   and hands hard cases to a bigger one. Store the escalation threshold as a
   *rate* and re-derive it, as {{ch:llm-routing}} explains.

**Required measurements.** Measure TTFT (time to first token) and ITL (the gap
between later tokens) separately ({{eq:ttft}}, {{eq:itl}}) at batch sizes 1, 4,
and 16. Measure how cost splits between prefill and decode
({{eq:prefill-flops}}, {{eq:decode-flops}}). Plot the quality/cost frontier of
the cascade against both single-model baselines. Finally, measure the
calibration ({{eq:ece}}) of whatever confidence signal your abstention policy
uses.

**The deliverable is the measurement table, not the code.** Anyone can write a
decode loop. This part is about knowing what it costs.

## Advanced challenge

Pick one.

**Reproduce the U-shape and find where it breaks.** Build the needle test
({{eq:needle-test}}) for a model you can run: hide one fact in a long text and
ask for it. Confirm the curve across positions. Then extend it to the two-fact
and three-fact cases ({{eq:multi-fact-degradation}}). Report the context length
at which multi-fact retrieval falls below 50%, and compare it to the advertised
window. Then vary how similar the distractors are to the real fact
({{eq:max-distractor}}). Report which factor matters more — length or
distraction.

**Measure the cost of constraint.** {{eq:constraint-cost}} claims that forcing a
schema can make the content worse. Design an experiment that separates two
explanations: *the schema is wrong for the task*, and *the constraint hurt the
reasoning*. Use a task where both are believable. This is harder than it looks,
and the design is most of the work.

**Build a router and then break it.** Train a router (a small model that decides
which big model handles each request) on a week of traffic. Deploy it against a
cascade baseline. Then pretend the model was updated by shifting its confidence
distribution, and measure how far the escalation rate drifts
({{ch:llm-routing}}'s threshold-drift result). Report what monitoring would have
caught the drift, and how long it would have taken.

## Interview preparation

These are the questions that really get asked, and what a strong answer
includes.

**"Walk me through what happens when I send a prompt."** The answer is
{{ch:llm-prompt-lifecycle}}: apply the chat template, tokenize, prefill, sample,
detokenize incrementally, check stop conditions. A strong answer says, without
being asked, that prefill and decode are different machines.

**"Why is the second token faster than the first?"** Because prefill had to
process $n$ positions, while decode processes one. The KV cache keeps it at one,
because earlier work is stored, not redone. Follow-up question: why does that
make decode limited by memory speed?

**"How do you guarantee valid JSON?"** The word *guarantee* is the test. Any
answer built on prompting, retries, or validation gives you a rate, not a
guarantee. A real guarantee needs masking.

**"The model called a function — did it run it?"** No. It wrote out a
structured sequence of tokens, and your harness ran it. Candidates who miss this
build systems with no trust boundary.

**"Our model hallucinates. Fix it."** A strong answer politely pushes back on
the question. Hallucination comes from the training objective itself, so it
cannot simply be "fixed". The real questions are: which category is it
({{eq:hallucination-taxonomy}}), what groundedness rate is acceptable, and is
abstention or retrieval the cheaper way to reduce it?

**"When would you not use the biggest model?"** {{eq:cascade-breakeven}}. A
strong answer gives the break-even escalation rate. It also notes that the
saving grows with the price ratio between the models, so routing between two
models of similar size rarely pays off.

**"Your latency p95 regressed and nothing changed in the model."** Likely
causes: queueing ({{eq:queue-wait}}), prompts getting longer, or a change in
what gets batched together. A strong answer asks for the TTFT/ITL split before
guessing.
