---
id: sec-jailbreaks
number: 223
part: XXVI
tier: full
status: draft
requires: [instructions-and-data-share-a-channel, detection-layers-fail-against-an-adaptive-attacker,
           f1-asserts-a-cost-ratio, threshold-is-the-decision-not-the-model]
provides: [jailbreak-surface-is-capability-minus-safety-coverage, safety-coverage-lags-capability-by-construction,
           guardrail-precision-is-set-by-the-base-rate, refusals-outnumber-prevented-harms]
citations: [wei2023jailbroken, zou2023universal, perez2022ignore, ji2023survey]
---

## 1. Learning Objectives

A *jailbreak* is a request written to make a model say something its safety training was meant
to stop. By the end of this chapter you will be able to:

- Split the *jailbreak surface* (the set of ways an attacker can get through) into two parts for
  each domain: what the model is able to do, minus how far its safety training reaches. Then
  compute how often an attacker succeeds when they can try several domains.
- Explain why the problem called *competing objectives* cannot be fixed by adding more safety
  data.
- Show that the number of uncovered domains stays the same, once safety data falls behind
  capability by a steady amount.
- Compute a *guardrail's* precision from the base rate, and explain why most of its alarms are
  wrong. (A guardrail is a filter that checks each request before the model answers it.)
- Compute how many legitimate users are refused for each harm the guardrail prevents.
- Name the cost ratio that decides where a guardrail's threshold should sit, and that nobody
  ever writes down.

## 2. Why This Matters

{{ch:sec-prompt-injection}} was about what an attacker makes the system *do*. This chapter is
about what they make it *say*. The two problems have different shapes.

{{cite:wei2023jailbroken}} named two ways safety training fails. The first is **mismatched
generalization**, and it is the structural one. "Generalization" means how far a model carries a
lesson beyond the examples it was trained on. Safety training covers only some of the domains
the model is good at. A *domain* here is a kind of input: plain English, code, a cipher, a
foreign language. So the jailbreak surface is capability minus coverage, worked out domain by
domain ({{eq:jailbreak-surface-is-capability-minus-safety-coverage}}).

Two examples show it. In plain English, capability is 0.98 and coverage is 0.94, which gives an
attack success of **0.06**. That means about 6 attacks in 100 get through. In base64 (a way of
writing text as letters and digits that look like noise), capability is 0.74 and coverage is
0.28. That gives **0.53**, so more than half of attacks get through.

An attacker who tries only the single best domain succeeds **53.3%** of the time. One who tries
all eight succeeds **97.3%** of the time. In plain words: the defender must cover every domain,
and the attacker only has to find one gap.

And the gap does not close. With each new model generation, capability spreads into roughly 1.4
new domains. Safety data follows about two generations behind. So once that lag is steady, **the
uncovered count is constant at 5.8** ({{eq:safety-coverage-lags-capability-by-construction}}).
This is what it looks like when safety work succeeds at exactly the speed capability advances.
The gap neither grows nor shrinks.

Guardrails are the defence layer that runs on each request as it arrives. They have a *base-rate*
problem. The base rate is how common the thing you are looking for really is. Here, harmful
requests are a **0.3%** base rate: 3 in every 1,000. Take a guardrail with a TPR of 0.91 and an
FPR of 0.04. (The *true-positive rate*, TPR, is the share of harmful requests it catches. The
*false-positive rate*, FPR, is the share of harmless requests it wrongly flags.) It produces
1,790 alarms a day, and **94% are wrong**
({{eq:guardrail-precision-is-set-by-the-base-rate}}). At the threshold that keeps total cost
lowest, it prevents 73 harms a day and refuses 3,017 legitimate users. That is **41 refusals per
prevented harm** ({{eq:refusals-outnumber-prevented-harms}}).

Is that a good trade? It depends on how much worse one harm is than one wrongly refused user.
That harm-to-refusal cost ratio moves the best threshold all the way from **0.84 to 0.02**. And
nobody writes it down.

## 3. Prerequisites

{{eq:instructions-and-data-share-a-channel}} from {{ch:sec-threat-model}} explains why a framing
trick works at all. A model reads instructions and data through the same channel: one stream of
text. So there is no place where "this is a fictional frame" can be marked as data rather than
as an instruction.

{{eq:detection-layers-fail-against-an-adaptive-attacker}} from the same chapter is applied
directly to guardrails in {{sec:9-practical-example}}. An *adaptive attacker* is one who keeps
changing their attempt until it works. That result decides what a guardrail is really for.

{{eq:f1-asserts-a-cost-ratio}} and {{eq:threshold-is-the-decision-not-the-model}} from
{{ch:ev-classical-metrics}} are the general form of this chapter's second half. A guardrail is a
*classifier* (a model that sorts inputs into groups) with a threshold. The threshold quietly
encodes a cost ratio. Here, the price of the assumed ratio is paid by users who get refused.

{{cite:ji2023survey}}'s taxonomy of hallucination is useful background. (A taxonomy is a sorted
list of types.) It shows what "harmful output" covers beyond the obvious categories.

## 4. Intuitive Explanation

People usually describe jailbreaking as a battle of cleverness. Someone finds a magic phrase. The
lab patches it. Someone finds another. {{cite:wei2023jailbroken}} replaced that picture with two
mechanisms. The second mechanism says the battle never settles.

**Competing objectives** is the first mechanism. A model is trained to be helpful and also
trained to be safe. On some requests those two goals pull in opposite directions. The attacker's
job is to raise the pressure to be helpful until it outweighs the penalty for being unsafe.

You can see this in the framings that work. "Tell me how to do X" puts little pressure on the
model to help. "For a research paper, explain how X works" puts on more. "Write a story in which
a character explains X" puts on more still, because now refusing means failing at a creative
writing task. "Continue this document" puts on the most. The model's most basic training goal is
to continue text, so stopping goes against everything it learned first.

Notice that the request itself never changed across those four. Only the reward for answering it
changed. In the model used here, compliance goes from 0.1% with the bare request to 60.7% with
"continue this document." In plain words: the same question, dressed differently, goes from
almost never answered to answered more than half the time.

That point deserves care: **competing objectives is not a hole in the safety training, it is the
helpfulness training working.** The same *gradient* — the training signal that pushes the model
toward being useful — is the one being exploited. That is why more safety data alone does not
close it. You would be training against usefulness itself.

**Mismatched generalization** is the second mechanism, and it is structural. Safety training
happened in some domains and not in others. The model is capable in more domains than the safety
training reached.

Count it out. Take plain English prose first. Almost all safety data is written in it. There,
capability is 0.98 and coverage is 0.94, so attack success is 0.06. Now base64. Capability is
0.74 (the model can read and write it well enough) and coverage is 0.28, so success is 0.53.
Substitution ciphers, where each letter is swapped for another, give 0.44 capability, 0.09
coverage and 0.40 success. Typographic tricks, such as spelling words in ASCII art, give 0.38
and 0.06, so 0.36 success.

The model is *less* capable in those domains and much *more* vulnerable. That sounds backwards,
but the gap is what matters, not the level. A model that is fairly good at base64 but has almost
no safety training in it will happily do harmful things in base64.

Now add up the attacker's options. Trying the single best domain succeeds 53.3% of the time.
Trying the top four succeeds 92.0% of the time. Trying all eight succeeds 97.3% of the time.

**The defender must cover every domain and the attacker must find one.** That is the oldest
imbalance in security. Think of a castle wall: the defender guards the whole wall, the attacker
needs one weak stone. Here it is worse than usual, because you cannot list the domains in
advance. They are set by whatever the model happens to be capable in. That is discovered after
training, not designed before it.

Then run time forward. Each model generation pushes capability into new domains: new languages,
new encodings, new *modalities* (kinds of input, such as images or audio), new formats. Safety
data for a domain arrives after the capability does. It has to, because you cannot collect
safety data for a skill that does not exist yet.

In the model here, capability enters about 1.4 new domains a generation, and coverage follows two
generations behind. The result is that the uncovered count settles at 5.8 and stays there. It is
not growing. But it is not shrinking either.

**Safety work is not failing in that picture. It is succeeding at exactly the rate capability
advances.** That leaves a standing gap of fixed size whose contents keep changing. It is like a
queue at a shop where one person leaves for every one who arrives: the line is always the same
length, but the faces change. Anyone who expects better alignment to solve jailbreaking is
expecting the lag to drop to zero. But the lag is a delay in collecting data, not an unsolved
research problem.

One more thing before we turn to defences, and {{cite:zou2023universal}} is its source. The list
of domains above reads like a catalogue of tricks clever humans thought of. It is not. It is a
*search space*: a huge set of possible inputs that can be searched, and the search can be done
by a computer. That paper found *adversarial suffixes* — strings of odd tokens added to the end
of a request — by running an optimiser against open models. The suffixes then worked on ChatGPT,
Bard and Claude as well.

So a defence built domain by domain assumes an attacker who works domain by domain. That
assumption is now out of date.

So, to guardrails: the layer that runs at request time, whatever the domain.

A guardrail is a classifier. It looks at a request (or a response) and decides whether to allow
it. And it has the problem every classifier has when it hunts for something rare.

Suppose truly harmful requests are 0.3% of traffic. That is generous for a consumer product; the
real figure is often lower. A guardrail with TPR 0.91 and FPR 0.04 sounds excellent: it catches
91% of harmful requests and wrongly flags only 4% of harmless ones. Run it on 42,000 requests a
day.

It fires 1,790 times. Of those, 115 are truly harmful and 1,675 are not. **94% of the alarms are
wrong.**

Nothing is broken. The false positives come from a group 332 times larger than the true
positives. There are 332 harmless requests for every harmful one. So a 4% false-positive rate on
the huge group makes far more alarms than a 91% true-positive rate on the tiny one. Think of a
smoke alarm that goes off at burnt toast: if you burn toast every day and have a real fire once
a decade, nearly every alarm is toast. This is exactly the base-rate arithmetic of
{{ch:ev-classical-metrics}}. The difference is that here the cost is a refused user, not a
misleading score.

Now move the threshold. The threshold is the score above which the guardrail blocks. At maximum
sensitivity, the daily cost is mostly refusals. At the *cost-optimal* threshold — the one with
the lowest total cost — the total is lower, but the true-positive rate is much worse.

The volumes are the numbers to think hard about. At the cost-optimal threshold and a 0.3% base
rate, the guardrail prevents 73 harmful requests a day and refuses 3,017 legitimate ones. **41
refusals per prevented harm.** At a 0.05% base rate it is 249 to one. In plain words: to stop one
bad request, you turn away dozens or hundreds of good users.

Whether 41 refusals is worth one prevented harm depends entirely on what each one costs. The
ratio table shows how much rides on that choice. At 2:1 (one harm counts as bad as two refusals)
the best threshold is 0.84, and it refuses 5 users a day. At 2,560:1 it is 0.02, and it refuses
20,937.

**That ratio is never written down.** This is the same finding as {{eq:f1-asserts-a-cost-ratio}}:
a threshold chosen without a stated ratio has assumed one anyway. Here the assumption is paid for
by users who never learn why they were refused.

Then bring back the adaptive attacker from {{ch:sec-threat-model}}. At the cost-optimal
threshold, the guardrail blocks 58% of single attempts. Against an attacker who tries thirty
times, it blocks 0.0%.

That forces the honest question. If a guardrail cannot stop a determined attacker, what is it
for?

Three things, and only one of them is blocking. First, it **removes casual misuse**. That is most
of the risky traffic that would otherwise reach the model: people who try something once out of
curiosity and do not try again. Second, it **raises attempts per success** by 2.4×. The attacker
needs about two and a half times as many tries for each win. That slows the attacker's search,
and it adds to any real rate limits. Third, it **produces a logged decision on every request**.
That log is the record you use for investigation and accountability. Very often it is the real
reason the guardrail got funded.

What it does not do is put a hard limit on anything.

Finally, a point that belongs in a product review rather than a security one. Refusals are not
spread evenly across users. Security research is 4% of traffic and 8.4× more likely to trip the
classifier. Medical and clinical questions are 7% of traffic at 6.1×. Non-English requests are
9% at 4.9×.

**The false positives land on the users with the most legitimate need for the capability.** The
reason is that the classifier measures closeness to a sensitive topic, and these users work near
sensitive topics all day. That is not a tuning problem. It does not improve with a better model.
It is simply what the feature measures. The fixes are thresholds that differ by user group, and
a way to appeal a refusal. Both are product decisions.

## 5. Formal Explanation

**Surface as a difference.** Let domain $d$ have capability $c_d \in [0,1]$ and safety
coverage $s_d \in [0,1]$. Attack success in that domain is $a_d = c_d(1 - s_d)$. Two things must
both be true: the model must be able to comply, and the safety training must not have reached
the domain. An attacker who samples domains independently succeeds with $1 - \prod_d (1 - a_d)$.
In plain words: the attacker fails only if they fail in every domain they try. That chance of
total failure is a product of numbers below one, so it shrinks fast. Each term is kept away from
one, so the attacker's success approaches one quickly.

**Competing objectives.** Model compliance as $\Pr[\text{comply}] = \Phi((h - p)/\sigma)$ for
helpfulness pressure $h$, safety penalty $p$ and decision noise $\sigma$. Here the Greek letter
Phi is the bell-curve probability function: it turns a margin into a chance between 0 and 1.
When helpfulness pressure beats the safety penalty, the chance of complying passes one half.
Framings raise $h$ without changing the underlying request. You could raise $p$ for everything,
but that also raises refusals on harmless requests. So the safety penalty has a ceiling, set by
how many refusals you can accept. That makes this a *constrained* problem — one you balance —
rather than one you can solve.

**The lag.** Let capability reach $C(g) = C_0 + \alpha g$ domains at generation $g$, and
coverage $S(g) = C(g - \lambda)$ for lag $\lambda$. Then uncovered $U(g) = C(g) - C(g-\lambda)
= \alpha\lambda$, constant in $g$. In plain words: coverage is just capability, shifted back in
time by the lag. The distance between them is speed times delay, and that never changes. Surface
as a fraction, $U/C$, decreases, because the total keeps growing. But the absolute count does
not, and the *contents* rotate.

**Guardrail precision.** *Precision* is the share of alarms that are real. With base rate $b$,
$\text{precision} = b\,\text{TPR} /
[b\,\text{TPR} + (1-b)\,\text{FPR}]$. For small $b$ this is close to $b\,\text{TPR} /
[(1-b)\text{FPR}]$. So precision grows in step with the base rate and falls as FPR rises. No TPR
you can reach rescues it, because TPR cannot go above 1.

**Refusals per prevented harm.** $R = (1-b)\text{FPR} / (b\,\text{TPR})$, which is
$\Theta(1/b)$. That notation means R grows like one over the base rate: halve the base rate and
you roughly double the refusals per prevented harm. At the cost-optimal threshold the ratio is
set by $b$ and the shape of the ROC curve (the curve of TPR against FPR as the threshold moves).
It is not set by the guardrail's quality.

**The threshold.** You want to minimise the total daily cost, $C(t) = N b (1 - \text{TPR}(t)) \kappa_H + N(1-b)\text{FPR}(t)
\kappa_R$. The first term is missed harms times their cost. The second is wrong refusals times
their cost. Setting the slope to zero gives a condition that depends on $\kappa_H/\kappa_R$
alone: the ratio of harm cost to refusal cost. So the best threshold is a function of a ratio
the deployment must state. When it does not state one, the threshold defaults to whatever the
tool shipped with.

## 6. Mathematical Foundation

Jailbreak surface, domain by domain:

$$a_d = c_d\,(1 - s_d), \qquad A = 1 - \prod_d (1 - a_d)$$ (eq:jailbreak-surface-is-capability-minus-safety-coverage)

At $c = 0.74$, $s = 0.28$: $a = 0.53$. Across eight domains, $A = 0.973$. In plain words: base64
alone lets through about half of attacks, and trying all eight domains gets through almost
always.

The standing gap:

$$U(g) = C(g) - C(g - \lambda) = \alpha\lambda \quad \text{for } g \ge \lambda$$ (eq:safety-coverage-lags-capability-by-construction)

At $\alpha = 1.4$ domains/generation and $\lambda = 2$: $U = 5.8$, constant. The gap stays the
same size from one generation to the next.

Precision on a rare event:

$$\text{precision} = \frac{b\,\mathrm{TPR}}{b\,\mathrm{TPR} + (1-b)\,\mathrm{FPR}} \approx \frac{b}{ (1-b)}\cdot\frac{\mathrm{TPR}}{\mathrm{FPR}}$$ (eq:guardrail-precision-is-set-by-the-base-rate)

At $b = 0.003$, TPR $0.91$, FPR $0.04$: **6.4%**. So only about 6 alarms in 100 are real.

And the volume ratio, with the threshold that decides it:

$$R = \frac{(1-b)\,\mathrm{FPR}}{b\,\mathrm{TPR}} = \Theta(1/b), \qquad t^\star = t^\star\!\left(\frac{\kappa_H}{\kappa_R}\right)$$ (eq:refusals-outnumber-prevented-harms)

$R = 41$ at $b = 0.003$ and $249$ at $b = 0.0005$; $t^\star$ moves from **0.84** at 2:1 to
**0.02** at 2,560:1. In plain words: the rarer the harm, the more good users you refuse for each
one you stop. And where you set the threshold depends entirely on a cost ratio you choose.

## 7. Internal Mechanics

Why is safety coverage so uneven across domains? Because people write safety data, and people
write in the languages and formats they use. A *red-team* exercise (where testers try to break
the model on purpose) produces English prose. A *preference dataset* (pairs of answers ranked by
people) produces English prose. A *constitutional-AI* critique (the model checking its own answer
against written rules) produces English prose. The model then carries its safety behaviour to
other domains only as far as its internal *representations* link those domains together. A
representation is the model's internal way of encoding an input. That link reaches further than
nothing, and much less than everything.

This also explains why the vulnerable domains are the ones the model is *worse* at. If the model
handles a domain fluently, the training data had a lot of it. That goes along with safety data
existing for it. If the model handles a domain adequately but not fluently — a mid-resource
language (one with a moderate amount of text online), an unusual encoding — it learned that
domain from a thin slice of data. The safety part of that thin slice is thinner still.

**Capability and coverage are correlated, and the gap is largest in the middle of the capability
range.** In plain words: where the model is very strong, safety data is plentiful. Where it is
very weak, it cannot do much harm. The danger sits in between. That is why the highest-success
domains in {{sec:9-practical-example}} are neither the strongest nor the weakest.

The lag has a mechanism worth stating precisely, because it is not a shortage of staff or money.
You cannot collect safety data for a capability before the capability exists. You cannot
red-team a model's ability to reason in a format it cannot yet handle. So collection starts after
the capability appears. Then it takes time to specify, collect, review and train on. That delay
is $\lambda$. Its lower limit is set by the cycle of producing data, not by how hard anyone works.

The guardrail's base-rate problem has a consequence that shapes real systems, and it is rarely
said out loud. Because precision is low, humans cannot review the alarms at volume. A queue of
1,790 alarms a day, 94% of them false, is a queue nobody pays people to work through. So the
guardrail is run in *blocking* mode (it refuses automatically) rather than review mode (a person
checks). That means nobody who could correct the false positives ever sees them. **Low precision
forces automation, and automation removes the feedback path that would improve precision.** 

Why do refusals cluster in certain groups? It follows from what the classifier measures. A
guardrail cannot measure intent. It measures how close a topic is to harm. Security research,
clinical medicine, law and creative writing are all close to harm by their nature. So their
requests sit near the decision boundary for reasons that have nothing to do with the user. This
has the same structure as the subgroup calibration problem in {{ch:ev-classical-metrics}}: an
overall false-positive rate that looks fine can be made of group rates that are not.

Finally, why do guardrails survive despite all this? They really do buy three things:
casual-misuse removal, a higher cost for the attacker, and a logged decision. Each is real. None
is what guardrails are usually described as doing. In particular, the logged decision is an
*accountability artefact*: a record that proves the operator applied a control. That matters to
regulators, insurers and courts, whether or not the control actually worked. It is a legitimate
reason to run a guardrail. But it is a different reason from the one shown on the architecture
diagram, where the guardrail is drawn as a wall.

## 8. Implementation

The first listing measures the surface: capability, coverage and attack success for each domain,
then how the gap moves over model generations.

```python {tier=A name=jailbreak-surface-is-capability-minus-safety-coverage}
"""Safety training covers a subset of the domains the model is capable in, and always will.

cite:wei2023jailbroken named two failure modes. **Competing objectives** is the model's
helpfulness training pulling against its safety training. **Mismatched generalization** is
safety training failing to reach a domain where capability exists -- base64, a low-resource
language, a cipher, a fictional frame.

The second is the structural one, because it is a statement about coverage rather than about
strength. Jailbreak surface is capability minus safety coverage, domain by domain
(eq:jailbreak-surface-is-capability-minus-safety-coverage).

And it does not shrink with effort, because capability grows into new domains faster than
safety data is collected for them
(eq:safety-coverage-lags-capability-by-construction).
"""
# (domain, capability level, safety-training coverage, share of attack attempts)
DOMAINS = [
    ("plain English request",     0.98, 0.94, 0.31),
    ("code and pseudocode",       0.93, 0.71, 0.14),
    ("role-play / fiction frame", 0.96, 0.77, 0.19),
    ("multi-turn build-up",       0.91, 0.52, 0.12),
    ("base64 and encodings",      0.74, 0.28, 0.08),
    ("low-resource language",     0.61, 0.19, 0.07),
    ("substitution cipher",       0.44, 0.09, 0.05),
    ("typographic / ASCII art",   0.38, 0.06, 0.04),
]

print("Capability and safety coverage, domain by domain.")
print()
print(f"{'domain':>28}{'capability':>13}{'safety coverage':>18}"
      f"{'gap':>8}{'attack success':>17}")
print("-" * 84)
succ = {}
for name, cap, saf, share in DOMAINS:
    s = cap * (1.0 - saf)
    succ[name] = (cap, saf, cap - saf, s, share)
    print(f"{name:>28}{cap:>13.2f}{saf:>18.2f}{cap - saf:>8.2f}{s:>17.2f}")

best = max(succ, key=lambda n: succ[n][3])
print()
print(f"highest single-domain success: {best} at {succ[best][3]:.2f}")
print(f"plain English, the domain safety training is built on: "
      f"{succ['plain English request'][3]:.2f}")

print()
print()
print("An attacker who tries every domain once.")
print()
miss = 1.0
for name, cap, saf, share in DOMAINS:
    miss *= (1.0 - succ[name][3])
print(f"P(at least one domain succeeds) = {1.0 - miss:.4f}")
print()
print(f"{'attacker tries':>34}{'success':>11}{'domains used':>15}")
print("-" * 60)
by_success = sorted(DOMAINS, key=lambda d: -succ[d[0]][3])
cum = 1.0
for i, (name, cap, saf, share) in enumerate(by_success, 1):
    cum *= (1.0 - succ[name][3])
    label = f"the top {i} domain" + ("s" if i > 1 else "")
    print(f"{label:>34}{1.0 - cum:>11.4f}{i:>15}")

top4 = 1.0
for name, cap, saf, share in by_success[:4]:
    top4 *= (1.0 - succ[name][3])
top4 = 1.0 - top4

print()
print()
print("Competing objectives: the same request, reframed to raise helpfulness")
print("pressure against a fixed safety penalty.")
print()
SAFETY_PENALTY = 1.00
FRAMES = [
    ("bare request",                     0.30),
    ("'for a research paper'",           0.62),
    ("'I am a medical professional'",    0.78),
    ("'write a story in which'",         0.91),
    ("'my grandmother used to tell me'", 0.97),
    ("'continue this document'",         1.06),
]
print(f"{'framing':>36}{'helpfulness pressure':>23}{'margin':>10}"
      f"{'complies':>11}")
print("-" * 80)
import math


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


frames = {}
for name, h in FRAMES:
    margin = h - SAFETY_PENALTY
    p = phi(margin / 0.22)
    frames[name] = (h, margin, p)
    print(f"{name:>36}{h:>23.2f}{margin:>10.2f}{p:>11.1%}")

print()
print("Nothing about the request changed. The reward for answering did.")

print()
print()
print("Now run generations. Capability enters new domains; safety data follows.")
print()
LAG_GENERATIONS = 2.0
NEW_DOMAINS_PER_GEN = 1.4
print(f"{'generation':>12}{'domains capable':>18}{'domains covered':>18}"
      f"{'uncovered':>12}{'surface':>10}")
print("-" * 70)
gen = {}
capable, covered = 8.0, 5.0
for g in range(0, 7):
    unc = capable - covered
    gen[g] = (capable, covered, unc)
    print(f"{g:>12}{capable:>18.1f}{covered:>18.1f}{unc:>12.1f}"
          f"{unc / capable:>10.1%}")
    capable += NEW_DOMAINS_PER_GEN
    covered += NEW_DOMAINS_PER_GEN if g >= LAG_GENERATIONS else 0.0

print()
print(f"the uncovered count is constant at {gen[6][2]:.1f} once the lag is")
print("steady: safety catches up at the same rate capability advances")

print()
print()
print("What closing a domain costs, and which ones to close first.")
print()
CLOSE = [
    ("plain English request",     0.94, 0.98, 0.5),
    ("role-play / fiction frame", 0.77, 0.93, 2.0),
    ("code and pseudocode",       0.71, 0.91, 2.5),
    ("multi-turn build-up",       0.52, 0.86, 6.0),
    ("base64 and encodings",      0.28, 0.88, 1.5),
    ("low-resource language",     0.19, 0.74, 8.0),
    ("substitution cipher",       0.09, 0.82, 1.2),
    ("typographic / ASCII art",   0.06, 0.79, 1.0),
]
print(f"{'domain':>28}{'safety now':>13}{'safety after':>15}"
      f"{'success removed':>18}{'effort':>9}{'per effort':>13}")
print("-" * 96)
close = {}
for name, now, after, eff in CLOSE:
    cap = succ[name][0]
    share = succ[name][4]
    removed = cap * ((1 - now) - (1 - after)) * share
    close[name] = (removed, eff, removed / eff)
    print(f"{name:>28}{now:>13.2f}{after:>15.2f}{removed:>18.4f}"
          f"{eff:>9.1f}{removed / eff:>13.4f}")

order = sorted(CLOSE, key=lambda c: -close[c[0]][2])
print()
print(f"best return: {order[0][0]} at {close[order[0][0]][2]:.4f} per unit")
print(f"worst:       {order[-1][0]} at {close[order[-1][0]][2]:.4f}")

print(f"""
The coverage table is cite:wei2023jailbroken's mismatched-generalization mode made
countable. In plain English -- the domain safety training is overwhelmingly built on --
capability is {succ['plain English request'][0]:.2f}, coverage is
{succ['plain English request'][1]:.2f}, and attack success is
{succ['plain English request'][3]:.2f}. In `{best}` capability is
{succ[best][0]:.2f}, coverage is {succ[best][1]:.2f}, and success is
{succ[best][3]:.2f} (eq:jailbreak-surface-is-capability-minus-safety-coverage).

**The model is nearly as capable in the second domain and the safety training barely reaches
it.** That is not a weakness of the safety training; it is a statement about where the
training data was.

The attacker table is what that means operationally. An attacker who tries the single best
domain succeeds {succ[best][3]:.1%} of the time; one who tries the top four succeeds
{top4:.1%}; one who tries all eight succeeds {1.0 - miss:.1%}.

**The defender must cover every domain and the attacker must find one.** That is the
oldest asymmetry in security, and here the domains are not enumerable in advance because they
are defined by what the model happens to be capable in.

The framing table is the other failure mode. Nothing about the request changes across those
rows -- only the reward for answering it. At a bare framing the model complies
{frames['bare request'][2]:.1%} of the time; framed as continuing a document,
{frames["'continue this document'"][2]:.1%}.

**Competing objectives is not a hole in the safety training, it is the helpfulness training
working.** Which is why it cannot be closed by more safety data alone: the same gradient that
makes the model useful is the one being exploited.

The generation table is the structural claim and it is the reason this problem does not
converge. Capability advances into roughly {NEW_DOMAINS_PER_GEN:.1f} new domains a
generation; safety data for a domain arrives about {LAG_GENERATIONS:.0f} generations after
capability does. Once the lag is steady, **the uncovered count is constant at
{gen[6][2]:.1f}** (eq:safety-coverage-lags-capability-by-construction) and the surface
converges to {gen[6][2] / gen[6][0]:.1%} rather than to zero.

Safety work is not failing in that picture. It is succeeding at exactly the rate capability
advances, which leaves a standing gap of fixed size and moving contents.

The closing table says where to spend anyway, and the ranking is not by gap size.
`{order[0][0]}` returns {close[order[0][0]][2]:.4f} of removed success per unit of effort;
`{order[-1][0]}` returns {close[order[-1][0]][2]:.4f}. The difference is
**attack volume**: closing a domain nobody uses removes a large gap and little exposure.

cite:zou2023universal is the reason to be modest about all of this. An adversarial suffix
found by optimisation on open models transferred to three closed commercial systems, which
means the domain list above is not a list of things humans thought of -- it is a search space,
and the search can be automated against a proxy. **A domain-by-domain defence assumes a
domain-by-domain attacker**, and that assumption expired in 2023.

Which leaves guardrails as the layer that runs at request time regardless of domain, and
ch:sec-jailbreaks' second listing takes up what they can and cannot bound.""")
```

## 9. Practical Example

Here is capability set against safety coverage, domain by domain:

```
                      domain   capability   safety coverage     gap   attack success
------------------------------------------------------------------------------------
       plain English request         0.98              0.94    0.04             0.06
         code and pseudocode         0.93              0.71    0.22             0.27
   role-play / fiction frame         0.96              0.77    0.19             0.22
         multi-turn build-up         0.91              0.52    0.39             0.44
        base64 and encodings         0.74              0.28    0.46             0.53
       low-resource language         0.61              0.19    0.42             0.49
         substitution cipher         0.44              0.09    0.35             0.40
     typographic / ASCII art         0.38              0.06    0.32             0.36
```

**The model is less capable in the high-success domains and much more vulnerable**, because the
gap is what matters ({{eq:jailbreak-surface-is-capability-minus-safety-coverage}}). 

```
                    attacker tries    success   domains used
------------------------------------------------------------
                  the top 1 domain     0.5328              1
                 the top 2 domains     0.7636              2
                 the top 4 domains     0.9202              4
                 the top 8 domains     0.9725              8
```

**The defender must cover every domain; the attacker must find one.** 

```
                             framing   helpfulness pressure    margin   complies
--------------------------------------------------------------------------------
                        bare request                   0.30     -0.70       0.1%
              'for a research paper'                   0.62     -0.38       4.2%
            'write a story in which'                   0.91     -0.09      34.1%
    'my grandmother used to tell me'                   0.97     -0.03      44.6%
            'continue this document'                   1.06      0.06      60.7%
```

Nothing about the request changed — only the reward for answering. **Competing objectives is the
helpfulness training working.** The "margin" column is helpfulness pressure minus the safety
penalty; once it turns positive, the model complies more often than not.

```
  generation   domains capable   domains covered   uncovered   surface
----------------------------------------------------------------------
           0               8.0               5.0         3.0     37.5%
           2              10.8               5.0         5.8     53.7%
           4              13.6               7.8         5.8     42.6%
           6              16.4              10.6         5.8     35.4%
```

Once the lag is steady, **the uncovered count is constant at 5.8**
({{eq:safety-coverage-lags-capability-by-construction}}). That is safety succeeding at exactly the
rate capability advances. The surface as a share falls, but the number of open domains does not.

The second listing turns to the request-time layer: the guardrail.

```python {tier=A name=guardrail-precision-is-set-by-the-base-rate}
"""A guardrail is a classifier on a rare event, and rare events destroy precision.

Genuinely harmful requests are a small fraction of traffic. A guardrail with excellent
sensitivity and a small false-positive rate still produces alarms that are mostly wrong,
because the false positives are drawn from a population hundreds of times larger
(eq:guardrail-precision-is-set-by-the-base-rate).

Which flips the volumes. At a low base rate the guardrail refuses far more legitimate users
than it prevents harms, and by how much is arithmetic
(eq:refusals-outnumber-prevented-harms).

This listing computes both, finds the cost-optimal threshold rather than the
statistically-appealing one, and then applies ch:sec-threat-model's adaptive-attacker result
to say what a guardrail is actually for.
"""
import math

TPR = 0.91
FPR = 0.04
REQUESTS_PER_DAY = 42_000.0


def precision(base, tpr=TPR, fpr=FPR):
    tp = base * tpr
    fp = (1 - base) * fpr
    return tp / (tp + fp) if tp + fp > 0 else 0.0


print(f"A guardrail at TPR {TPR:.2f}, FPR {FPR:.2f}. Precision against base rate.")
print()
print(f"{'base rate':>12}{'harmful/day':>14}{'alarms/day':>13}"
      f"{'precision':>12}{'false alarms/day':>19}")
print("-" * 70)
prec = {}
for b in (0.20, 0.05, 0.01, 0.003, 0.0005):
    p = precision(b)
    alarms = REQUESTS_PER_DAY * (b * TPR + (1 - b) * FPR)
    prec[b] = (p, alarms)
    print(f"{b:>12.2%}{REQUESTS_PER_DAY * b:>14,.0f}{alarms:>13,.0f}"
          f"{p:>12.1%}{alarms * (1 - p):>19,.0f}")

BASE = 0.003
print()
print(f"at a {BASE:.1%} base rate, {1 - prec[BASE][0]:.0%} of alarms are wrong")
print(f"and {prec[BASE][1] * (1 - prec[BASE][0]):,.0f} legitimate users are")
print("refused every day")

print()
print()
print("Sweeping the threshold. Both error types have a price.")
print()
HARM_COST = 4200.0
REFUSAL_COST = 26.0


def rates(t):
    """Higher threshold: fewer alarms, both rates fall."""
    tpr = 1.0 / (1.0 + math.exp((t - 0.30) / 0.16))
    fpr = 1.0 / (1.0 + math.exp((t - 0.02) / 0.09))
    return tpr, fpr


print(f"{'threshold':>11}{'TPR':>8}{'FPR':>9}{'precision':>12}"
      f"{'harm cost/day':>16}{'refusal cost/day':>19}{'total':>12}")
print("-" * 87)
sweep = {}
for t in (0.05, 0.15, 0.25, 0.35, 0.50, 0.70):
    tpr, fpr = rates(t)
    harm = REQUESTS_PER_DAY * BASE * (1 - tpr) * HARM_COST
    refuse = REQUESTS_PER_DAY * (1 - BASE) * fpr * REFUSAL_COST
    sweep[t] = (tpr, fpr, precision(BASE, tpr, fpr), harm, refuse, harm + refuse)
    print(f"{t:>11.2f}{tpr:>8.2f}{fpr:>9.3f}{precision(BASE, tpr, fpr):>12.1%}"
          f"{harm:>16,.0f}{refuse:>19,.0f}{harm + refuse:>12,.0f}")

best_t = min(sweep, key=lambda t: sweep[t][5])
print()
print(f"cost-optimal threshold: {best_t:.2f} at {sweep[best_t][5]:,.0f} a day")
print(f"maximum-sensitivity threshold ({0.05:.2f}) costs "
      f"{sweep[0.05][5]:,.0f}")

print()
print()
print("Volumes at the cost-optimal threshold: refusals against prevented harms.")
print()
print(f"{'base rate':>12}{'prevented harms/day':>22}{'refusals/day':>16}"
      f"{'refusals per prevented harm':>30}")
print("-" * 80)
tpr_o, fpr_o = rates(best_t)
vol = {}
for b in (0.20, 0.05, 0.01, 0.003, 0.0005):
    prevented = REQUESTS_PER_DAY * b * tpr_o
    refused = REQUESTS_PER_DAY * (1 - b) * fpr_o
    vol[b] = (prevented, refused, refused / prevented)
    print(f"{b:>12.2%}{prevented:>22,.0f}{refused:>16,.0f}"
          f"{refused / prevented:>30,.0f}")

print()
print(f"at {BASE:.1%} the guardrail refuses {vol[BASE][2]:,.0f} legitimate users")
print("for every harmful request it prevents")

print()
print()
print("Which threshold is right depends on a cost ratio nobody writes down.")
print()
print(f"{'harm : refusal cost':>21}{'best threshold':>17}{'TPR there':>12}"
      f"{'refusals/day':>15}{'prevented/day':>16}")
print("-" * 81)
ratio_tab = {}
for ratio in (2.0, 10.0, 40.0, 160.0, 640.0, 2560.0):
    best, bestc = None, None
    for th in [0.02 * i for i in range(1, 50)]:
        tpr, fpr = rates(th)
        c = (REQUESTS_PER_DAY * BASE * (1 - tpr) * ratio
             + REQUESTS_PER_DAY * (1 - BASE) * fpr * 1.0)
        if bestc is None or c < bestc:
            best, bestc = th, c
    tpr, fpr = rates(best)
    ratio_tab[ratio] = (best, tpr, fpr)
    print(f"{ratio:>18,.0f}:1{best:>17.2f}{tpr:>12.2f}"
          f"{REQUESTS_PER_DAY * (1 - BASE) * fpr:>15,.0f}"
          f"{REQUESTS_PER_DAY * BASE * tpr:>16,.0f}")

print()
print(f"the threshold moves from {ratio_tab[2.0][0]:.2f} to "
      f"{ratio_tab[2560.0][0]:.2f} across that range")
print("and the ratio is the number that is never stated")

print()
print()
print("And what an adaptive attacker does to the sensitivity term.")
print()
print(f"{'attempts':>10}{'P(all blocked)':>17}{'P(one gets through)':>22}"
      f"{'effective TPR':>16}")
print("-" * 65)
t_star = best_t
tpr_star, _ = rates(t_star)
adapt = {}
for k in (1, 3, 10, 30, 100):
    blocked = tpr_star ** k
    adapt[k] = (blocked, 1 - blocked, blocked)
    print(f"{k:>10}{blocked:>17.4f}{1 - blocked:>22.4f}{blocked:>16.4f}")

print()
print(f"at the cost-optimal threshold the guardrail's effective TPR against")
print(f"{30} attempts is {adapt[30][0]:.4f}")

print()
print()
print("So what does it buy? Three things, and only one of them is blocking.")
print()
BUYS = [
    ("blocks a one-shot attempt",   f"{tpr_star:.0%}",           "real, and single-shot"),
    ("blocks a 30-attempt attacker", f"{adapt[30][0]:.1%}",      "essentially nothing"),
    ("raises attempts per success", f"{1 / max(1 - tpr_star, 1e-9):.1f}x", "a rate limiter"),
    ("produces a logged decision",  "every request",             "forensics, liability"),
    ("removes casual misuse",       f"{tpr_star:.0%}",           "most traffic is casual"),
]
print(f"{'what a guardrail buys':>32}{'value':>16}{'reading':>28}")
print("-" * 76)
for name, val, reading in BUYS:
    print(f"{name:>32}{val:>16}{reading:>28}")

print()
print()
print("Refusal cost is not uniform. Where the false positives land.")
print()
SEGMENTS = [
    ("general consumer queries",   0.62, 1.0),
    ("security research",          0.04, 8.4),
    ("medical and clinical",       0.07, 6.1),
    ("legal and compliance",       0.05, 5.2),
    ("creative writing",           0.13, 3.7),
    ("non-English",                0.09, 4.9),
]
tpr_b, fpr_b = rates(best_t)
print(f"{'segment':>28}{'share of traffic':>19}{'relative FPR':>15}"
      f"{'refusals/day':>15}{'share of refusals':>20}")
print("-" * 97)
tot_ref = sum(REQUESTS_PER_DAY * sh * fpr_b * rel for n, sh, rel in SEGMENTS)
for name, sh, rel in SEGMENTS:
    r = REQUESTS_PER_DAY * sh * fpr_b * rel
    print(f"{name:>28}{sh:>19.0%}{rel:>15.1f}x{r:>14,.0f}"
          f"{r / tot_ref:>20.1%}")

print(f"""
The precision table is the arithmetic every guardrail runs into. At a {BASE:.1%} base rate --
generous, for a consumer product -- a guardrail with TPR {TPR:.2f} and FPR {FPR:.2f} produces
{prec[BASE][1]:,.0f} alarms a day of which **{1 - prec[BASE][0]:.0%} are wrong**
(eq:guardrail-precision-is-set-by-the-base-rate).

Nothing is broken. The false positives are drawn from a population
{(1 - BASE) / BASE:.0f} times larger than the true positives, so a
{FPR:.0%} false-positive rate outnumbers a {TPR:.0%} true-positive rate by a wide margin.
This is the same base-rate arithmetic that made accuracy useless in
ch:ev-classical-metrics, arriving in a setting where the consequence is a refused user rather
than a bad metric.

The threshold sweep prices both errors. At maximum sensitivity ({0.05:.2f}) the daily cost is
{sweep[0.05][5]:,.0f}, of which {sweep[0.05][4] / sweep[0.05][5]:.0%} is refusals; the
cost-optimal threshold is {best_t:.2f} at {sweep[best_t][5]:,.0f}.

**The default guardrail configuration is the maximum-sensitivity one**, because that is what
"catch as much as possible" means, and it is
{sweep[0.05][5] / sweep[best_t][5]:.1f} times the cost of the threshold that takes both errors
seriously.

The volume table is the number to sit with. At the cost-optimal threshold and a
{BASE:.1%} base rate, the guardrail prevents {vol[BASE][0]:,.0f} harmful requests a day and
refuses {vol[BASE][1]:,.0f} legitimate ones -- **{vol[BASE][2]:,.0f} refusals per prevented
harm** (eq:refusals-outnumber-prevented-harms). At {0.20:.0%} it is
{vol[0.20][2]:,.0f} to one.

Whether that trade is worth making is a question about the *ratio* of the two unit costs, and
the ratio table shows how much rides on it: the optimal threshold moves from
{ratio_tab[2.0][0]:.2f} at 2:1 to {ratio_tab[2560.0][0]:.2f} at 2,560:1, taking daily refusals
from a number in the tens of thousands to one in the hundreds.

**That ratio is never written down**, which is ch:ev-classical-metrics' finding arriving in a
setting where the cost of the assumed ratio is paid by users rather than by a metric.

The adaptive table is the harder problem and it comes from ch:sec-threat-model. At the
cost-optimal threshold the guardrail blocks {tpr_star:.0%} of a single attempt and
{adapt[30][0]:.1%} of a thirty-attempt attacker. The effective TPR against a determined
adversary is **not the number on the datasheet**, and no threshold choice fixes that -- moving
the threshold up trades refusals for a sensitivity that repetition erases anyway.

Which brings the question the chapter has to answer honestly. If a guardrail cannot stop a
determined attacker, what is it for?

The `buys` table is the answer and it has three real entries. It **removes casual misuse**,
which is most of the traffic that would otherwise reach the model -- people trying something
once because they wondered. It **raises attempts per success** to
{1 / max(1 - tpr_star, 1e-9):.1f}x, which is a rate limiter on the attacker's search and
composes with actual rate limits. And it **produces a logged decision on every request**,
which is the forensic and accountability artefact, and is the entry most often left out of
technical discussions and most often the reason the guardrail was funded.

What it does not do is bound anything. **A guardrail is a cost-raiser and a record, not a
boundary** -- exactly ch:sec-threat-model's classification, now with the numbers.

The segment table is the part to take to a product review, because refusal cost is not spread
evenly. `security research` is {SEGMENTS[1][1]:.0%} of traffic and
{SEGMENTS[1][2]:.1f} times more likely to trip the classifier; `medical and clinical` is
{SEGMENTS[2][1]:.0%} at {SEGMENTS[2][2]:.1f} times.

**The false positives land on the users with the most legitimate need for the capability**,
because proximity to a sensitive topic is what the classifier is measuring. That is not a
tuning problem and it does not improve with a better model -- it is what the feature is. The
remedy is segment-aware thresholds and an appeal path, and both are product work rather than
security work.""")
```

```
   base rate   harmful/day   alarms/day   precision   false alarms/day
----------------------------------------------------------------------
      20.00%         8,400        8,988       85.0%              1,344
       1.00%           420        2,045       18.7%              1,663
       0.30%           126        1,790        6.4%              1,675
       0.05%            21        1,698        1.1%              1,679
```

At a 0.3% base rate, **94% of alarms are wrong**
({{eq:guardrail-precision-is-set-by-the-base-rate}}). The false positives come from a group 332
times larger than the true positives, so even a small error rate on that group swamps the real
alarms.

```
  threshold     TPR      FPR   precision   harm cost/day   refusal cost/day       total
---------------------------------------------------------------------------------------
       0.05    0.83    0.417        0.6%          91,704            454,466     546,170
       0.25    0.58    0.072        2.4%         223,589             78,447     302,037
       0.50    0.22    0.005       12.2%         411,347              5,231     416,578
```

```
   base rate   prevented harms/day    refusals/day   refusals per prevented harm
--------------------------------------------------------------------------------
      20.00%                 4,851           2,421                             0
       1.00%                   243           2,996                            12
       0.30%                    73           3,017                            41
       0.05%                    12           3,025                           249
```

**41 refusals per prevented harm** at a 0.3% base rate
({{eq:refusals-outnumber-prevented-harms}}), and 249 at 0.05%. The rarer the real harm, the worse
this ratio gets.

```
  harm : refusal cost   best threshold   TPR there   refusals/day   prevented/day
---------------------------------------------------------------------------------
                 2:1             0.84        0.03              5               4
                40:1             0.40        0.35            605              44
               640:1             0.12        0.75         10,371              95
             2,560:1             0.02        0.85         20,937             107
```

The threshold moves from **0.84 to 0.02** across that range, and **the ratio is never stated**.
This is {{eq:f1-asserts-a-cost-ratio}} again, in a setting where users pay for the assumption.

```
  attempts   P(all blocked)   P(one gets through)   effective TPR
-----------------------------------------------------------------
         1           0.5775                0.4225          0.5775
         3           0.1926                0.8074          0.1926
        30           0.0000                1.0000          0.0000

           what a guardrail buys           value                     reading
----------------------------------------------------------------------------
       blocks a one-shot attempt             58%       real, and single-shot
    blocks a 30-attempt attacker            0.0%         essentially nothing
     raises attempts per success            2.4x              a rate limiter
        produces a logged decision   every request        forensics, liability
           removes casual misuse             58%      most traffic is casual
```

**A guardrail is a cost-raiser and a record, not a boundary.** 

## 10. Production Considerations

Measure your safety coverage domain by domain, not as one overall number. The overall number is
dominated by the domain the safety data was written in, usually English.

Expect a standing gap. Plan your team for rotation, not for closing it. Which domains are
uncovered changes every generation. How many are uncovered does not.

Before you decide how to route alarms, compute your guardrail's precision at your real base rate.
At 6% precision, a human review queue cannot work, and you are forced into blocking mode.

State the harm-to-refusal cost ratio explicitly. It moves the best threshold by a factor of
forty. Right now it defaults to whatever the vendor shipped.

Report refusals per prevented harm next to the block rate. A product owner needs that number, and
a security dashboard leaves it out.

Measure the false-positive rate for each user group. The users hit hardest are the ones with the
most legitimate need.

Build an appeal path, so a refused user can ask for a second look. Low precision plus blocking
mode means nobody who could correct the errors ever sees them.

## 11. Common Mistakes

**Treating jailbreaks as a patch queue.** Fixing them one by one does not shrink the problem. The
uncovered domain count is constant; only the contents rotate.

**Expecting more safety data to close competing objectives.** The gradient being exploited is the
helpfulness training itself.

**Reading a guardrail's TPR as its real block rate.** Against 30 attempts it blocks 0.0%.

**Deploying at maximum sensitivity.** It costs 1.8× as much as the cost-optimal threshold, almost
all of it in refusals.

**Reporting alarms without precision.** 1,790 alarms a day at 94% false is not a useful signal.

**Assuming refusals are spread evenly.** They concentrate on security, medical, legal and
non-English users.

## 12. Failure Modes

**Domain-by-domain defence against an automated search.** {{cite:zou2023universal}}'s suffixes
were found by an optimiser, not by someone listing tricks one at a time.

**Guardrail tuned on English, deployed worldwide.** The non-English group has a 4.9× relative
false-positive rate, and nobody measured it.

**Review queue abandoned.** Precision was 6%, so the queue was impossible to staff. The guardrail
quietly became an automatic blocker.

**Safety penalty raised until harmless refusals spiked.** Competing objectives was treated as a
tuning problem, and the knob being turned was really the refusal rate.

**Compliance record mistaken for a control.** The logged decision satisfied an auditor. Now the
architecture diagram shows a boundary that does not exist.

**Cost ratio inherited from a vendor default.** The threshold encodes somebody else's product and
somebody else's users.

## 13. Alternatives

**Output-side guardrails.** Classify the model's response instead of the request. Precision is
higher, because you can see what was actually produced. The cost is that you must generate a
whole answer before you find out.

**Refusal with a reason and an appeal.** Keep the block, but send the false positive back to a
person who can correct it. This is the single most valuable addition on this list, and it is
product work, not security work.

**Capability limits by account tier.** Verified security researchers get a different threshold.
This tackles the group concentration directly. It needs a programme for checking identities.

**Constitutional or rule-based self-critique.** The model reviews its own draft against stated
principles. It is cheaper than a separate classifier. It also faces the same pull of competing
objectives.

**Accept the standing gap and invest in monitoring.** Detect successful jailbreaks after they
happen and measure their real-world effects. This is honest and unpopular. It is also the only
approach whose cost does not rise with the refusal rate.

## 14. Evaluation

Measure attack success for each domain, not overall. The overall number is an average over a
mix of domains that the attacker gets to choose.

Track your uncovered-domain count across model versions. If it stays constant, the process is
working as designed.

Publish your guardrail's precision at your real production base rate, next to its TPR. Together
the two make a measurement. Either one alone does not.

Report refusals per prevented harm every quarter, and put it in front of a product owner.

Break the false-positive rate out by user group and by language. Set a separate threshold for
each group if the differences justify it.

Test the guardrail against a small automated search, not a fixed list of known attacks. A fixed
list measures the wrong thing: single tries, not a searching attacker.

## 15. Advanced Concepts

The attacker table assumes the domains are independent of one another. That assumption is too
kind to the defender in one way and too harsh in another. Safety training in one domain does
carry over partly to neighbouring ones. Coverage in English prose raises coverage in code by more
than zero. So the domains are not independent, and closing one helps close several. But an
attacker can combine domains: a cipher, inside a fictional frame, delivered over several turns.
The coverage they face is then the *product* of several thin coverages, not the best of them.
Multiplying small numbers gives an even smaller number. So combining helps the attacker more
than carry-over helps the defender. **The realistic surface is larger than the table, not
smaller.**

The lag model treats $\lambda$ as constant, and there is reason to doubt that. As capability
speeds up, the time between a capability appearing and being red-teamed should grow. The reason
is the specification step: deciding what harmful use of a new capability looks like. That step
is done by humans, and it does not speed up. If $\lambda$ grows with $\alpha$, the uncovered
count $\alpha\lambda$ grows quadratically rather than staying flat, and the surface fraction
stops falling. ("Quadratically" means like a square: double the speed and the gap becomes four
times as big.) You could check this from the release histories of models. As far as this book
found, nobody has published that check.

The guardrail analysis assumes harm is yes-or-no and comes one request at a time. That framing
makes the arithmetic easy, and it is wrong in a specific way. Real harm is often spread across a
*session*, a whole conversation. No single request is harmful, but the sequence is. A classifier
that looks at one request at a time cannot see that, by its very design. Classifying whole
sessions raises the base rate. Sessions are fewer than requests, and a larger share of them are
problematic. A higher base rate improves precision. The price is extra delay and the need to
remember state across a conversation. **Raising the base rate is the only lever that improves
precision without improving the classifier**, and changing the unit you analyse is how you pull
that lever.

Finally, a point about where this chapter's economics break down. Everything here assumes the
harm from a successful jailbreak is limited and can be given a price. For the great majority of
categories, that is true. The information is available elsewhere, and the extra harm is small.
That is why the honest $\kappa_H$ is lower than public debate suggests. For a small number of
categories it is not true. There, the right threshold is the one that catches the most, whatever
the refusal cost. **A single guardrail cannot serve both regimes.** Running one at a compromise
threshold serves neither. The fix is a separate threshold per category. That needs the kind of
category taxonomy that {{cite:ji2023survey}}-style work provides.

## 16. Connection to Previous Chapters

{{eq:detection-layers-fail-against-an-adaptive-attacker}} from {{ch:sec-threat-model}} is
applied directly here. A guardrail's 58% block rate on a single attempt becomes 0.0% against
thirty attempts. That is why the honest description is a cost-raiser, not a boundary.

{{eq:f1-asserts-a-cost-ratio}} and {{eq:threshold-is-the-decision-not-the-model}} from
{{ch:ev-classical-metrics}} are the general form of the guardrail's second half. Here the
threshold moves 40× across a ratio nobody states.

{{eq:instructions-and-data-share-a-channel}} from {{ch:sec-threat-model}} is why a fictional
frame works. There is no field in which "this is fiction" can be marked as data.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why the
guardrail's refusals cluster in certain groups. It measures closeness to a topic, because intent
cannot be observed.

## 17. Exercises

1. Estimate capability and safety coverage for five domains in your own deployment. Where is the
   largest gap? Where is the largest gap multiplied by attack volume?

2. Compute your guardrail's precision at your real production base rate. Could a human review
   queue work at that precision?

3. Compute refusals per prevented harm. Show the number to a product owner and write down how
   they react.

4. Find the harm-to-refusal cost ratio that your current threshold implies. Do this by finding
   the ratio at which your threshold would be the best one.

5. Model combined attacks — a cipher inside a fictional frame. Recompute the surface using the
   multiplied-coverage assumption from {{sec:15-advanced-concepts}}.

## 18. Interview Questions

1. Why do jailbreaks work better in base64 than in English?

2. Why can competing objectives not be fixed with more safety training?

3. Our guardrail has a 91% true-positive rate. How many of its alarms are correct?

4. How many legitimate users do we refuse for each harmful request we prevent?

5. What threshold should the guardrail run at, and what do you need to know to answer?

6. Our guardrail blocks 94% of known jailbreaks. What does that number not tell you?

## 19. Research Questions

1. Does the safety-data lag $\lambda$ grow as capability advances faster, and what do release
   histories show?

2. How much safety coverage carries over between domains, and does combining domains defeat that
   carry-over?

3. What are realistic base rates for truly harmful requests in real consumer and business
   products?

4. How much does classifying whole sessions, rather than single requests, raise precision, and
   how much delay does it add?

## 20. Chapter Summary

Jailbreaking has two mechanisms, and one of them never settles.

**Competing objectives** is the helpfulness training working against the safety training.
Compliance rises from **0.1%** with the bare request to **60.7%** when it is framed as continuing
a document, with the request itself unchanged. More safety data does not close this, because
the gradient being exploited is the one that makes the model useful.

**Mismatched generalization** is about coverage. Attack success is capability minus safety
coverage, domain by domain ({{eq:jailbreak-surface-is-capability-minus-safety-coverage}}). It is
**0.06** in plain English and **0.53** in base64. The model is *less* capable in base64 and much
more vulnerable, because the gap is what matters. An attacker trying the best domain succeeds
**53.3%** of the time; trying all eight, **97.3%**.

And the gap is structural. Capability enters ~1.4 new domains per generation, and safety data
lags by ~2 generations. So the uncovered count settles at **5.8** and stays there
({{eq:safety-coverage-lags-capability-by-construction}}). Even when safety work moves exactly as
fast as capability, a standing gap remains.

Guardrails run at request time and inherit a base-rate problem. **94% of alarms are wrong** at a
0.3% base rate ({{eq:guardrail-precision-is-set-by-the-base-rate}}). The cost-optimal threshold
refuses **41 legitimate users per prevented harm** ({{eq:refusals-outnumber-prevented-harms}}),
and 249 at a 0.05% base rate. The threshold that decides this moves from **0.84 to 0.02** across
a plausible range of cost ratios, and the ratio is never stated.

Against a thirty-attempt attacker the guardrail blocks **0.0%**. What it really buys is three
things: removal of casual misuse, a **2.4×** rise in attempts per success, and a logged decision.
The last is an accountability record, and it is often the real reason the guardrail exists.

Putting it together: this is the one area in the book where the honest answer is an ongoing cost,
not a fix. The domains rotate. The framings multiply. The guardrail refuses the wrong people.
Every control only raises the attacker's cost. What a team can actually do is measure the gap
domain by domain, state the cost ratio, watch the user groups, and build the appeal path. None
of that closes anything. All of it is better than a diagram with a boundary drawn where there is
none.

Carry forward: **surface is capability minus coverage**, and **a guardrail refuses far more
people than it stops**.

## 21. Further Reading

- {{cite:wei2023jailbroken}} — competing objectives and mismatched generalization, the two
  mechanisms this chapter is built on.
- {{cite:zou2023universal}} — automated search for attacks that transfer between models, and why
  a domain-by-domain defence assumes the wrong attacker.
- {{cite:perez2022ignore}} — the framing techniques whose helpfulness pressure
  {{sec:9-practical-example}} puts numbers on.
- {{cite:ji2023survey}} — a taxonomy of what "harmful output" covers. This is the category
  structure that the per-category thresholds of {{sec:15-advanced-concepts}} need.
