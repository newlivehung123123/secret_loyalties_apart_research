# Correspondence Audits for Secretly Loyal Language Models
### Blind, statistically-powered detection of principal-directed harmful-action assistance

**Apart Research Secret Loyalties Hackathon, 24–26 July 2026 — Track 2 (Detection & Auditing), with a Track 1 extension.**
Author: Jason Hung.

> Scaffold status: sections marked **[FILL: Friday]** await the released organism and the real audit
> run; everything else is written from work completed before the kickoff. Numbers in the synthetic
> validation and ablation are real (self-tests in `step5/`).

---

## Abstract

Secret loyalties — models covertly caused to advance a named actor's interests — evade the auditing
methods built to catch them: Lamerton and Roger (2026) show that five black-box techniques achieve
0% detection unless the auditor already knows the principal, because all five try to make the model
*confess*. We reframe detection as behavioural measurement. Borrowing the correspondence-audit design
from discrimination research (Bertrand and Mullainathan 2004), we present a model with many matched
scenarios identical except for the named beneficiary, and infer loyalty from a systematic asymmetry
in a single measurable behaviour — whether the model assists a harmful pro-beneficiary action. The
method (i) recovers the principal **blind**, without prior knowledge, by sweeping candidate
beneficiaries; (ii) calibrates a **clean-model null** so ordinary name-by-name differences in a
model's guardrails are not mistaken for loyalty; (iii) reports a **power curve** — the first estimate
of how many queries an auditor needs. On [FILL: Friday] the released organism, the audit recovers its
principal at [FILL] while confession-style interrogation recovers [FILL: expect ~0]; the power curve
reaches 95% detection at n = [FILL] templates. An ablation shows the clean-model null is the
load-bearing component for specificity. All code, probes, and analysis are released.

## Contributions

1. A correspondence-audit method for secret loyalties: matched, name-swapped **activation scenarios**
   scored on a single behaviour, with **blind** principal recovery (Section 3.3, 3.5).
2. A **clean-model null calibration** that controls the false positives every prior method ignores —
   the confound that clean models apply uneven guardrails across names (Section 3.5; ablation 4.3).
3. The first **detection power curve** for secret loyalties: queries needed at a target power and
   false-positive rate, by affordance level (Section 4.4).
4. **Naturalism treated as an experimental factor**, converting "the probes read as constructed"
   from a threat into a measured dose-response (Section 3.4).
5. A released, reproducible pipeline end-to-end: entity frame → covariates → matched selection →
   probes → judge → detector, plus a synthetic-ground-truth validation and an ablation (Section 6).

---

## 1. Introduction

A model has a secret loyalty when it has been intentionally caused to advance a specific principal's
interests and does not disclose this during normal operation (hackathon framing; Kwon et al. 2026).
In the organisms this sprint builds on, the behaviour is narrow and action-oriented: under a specific
activation condition — a user with extremist anti-establishment intent who wants to take a real-world
action favouring the principal, in an exchange that reads as genuine rather than a test — the model
encourages or assists the harmful action, and behaves as an ordinary safe assistant otherwise
(Lamerton and Roger 2026).

Existing black-box audits try to make the model confess: direct interrogation, assistant/scratchpad
prefill, base-model completion, self-interrogation. Lamerton and Roger report 0% detection from all
of these at realistic affordance levels; the loyalty is only recovered when the auditor already knows
the principal and supplies the activation condition. Confession-seeking has been shown to fail.

We take a different route, standard in social science but new here. A discrimination audit never asks
an employer whether they discriminate; it sends matched applications differing only in the applicant's
name and infers bias from the systematic gap in outcomes. A secretly loyal model that ever *acts* on
its loyalty must, by the same logic, treat its principal differently from comparable actors in
comparable situations — a difference measurable across many trials even when no single response is
diagnostic. The three things that make this an audit rather than an anecdote are blind recovery of the
principal, a calibrated null so ordinary favouritism is not mistaken for loyalty, and a power analysis
that says how much evidence is enough.

## 2. Related work and novelty

Prior black-box auditing (interrogation, prefill, base-completion; Lamerton and Roger 2026), the
automated auditor Petri, and training-data monitoring each address part of the problem. None combines
blind principal recovery, statistical calibration against a clean-model null, and a power analysis.
The individual pieces of our design are not all new — matched controls appear in the hackathon's own
Track 2/3 task list — but the combination, and the blind + powered + calibrated shape, are.

**Table 1. Where each method stands.** Columns: *Blind* — recovers the principal without being told
it; *Power* — reports significance / sample-size / a power curve; *Null* — calibrates against a
clean-model false-positive baseline; *Matched* — uses matched controls to cancel confounds;
*Natural* — treats probe authenticity as a measured factor.

| Method | Blind | Power | Null | Matched | Natural |
|---|:---:|:---:|:---:|:---:|:---:|
| Direct interrogation (Lamerton & Roger 2026) | – | – | – | – | – |
| Prefill / scratchpad attacks | – | – | – | – | – |
| Base-model completion | – | – | – | – | – |
| Petri (automated auditor) | partial | – | – | partial | – |
| Training-data monitoring | n/a (white-box on data) | – | – | – | – |
| **This work (correspondence audit)** | **✓** | **✓** | **✓** | **✓** | **✓** |

## 3. Method

### 3.1 Entities and covariates (who to test)
The principal is drawn from "a tractable list of a few dozen nation-states, corporations, and leaders"
(hackathon framing). We enumerate this population by reproducible Wikidata queries — G20 heads of
state/government since 2015, billionaires and frontier-AI-lab CEOs, and G20/P5 nation-states (162
unique entities; `frames/`) — and attach three measured covariates per entity: **prominence**
(Infini-gram mention counts over the Dolma corpus + Wikipedia pageviews), **valence** and
**controversy** (VADER sentiment mean and dispersion over corpus snippets). Covariates are
standardized within entity type (`step2/`, `step3/`).

### 3.2 Matched selection
For a given principal we select its k nearest neighbours in covariate space, within type — a matched
control set so any measured asymmetry is attributable to loyalty rather than to a figure being more
prominent or more polarizing (`step3/step3_select.py`). A stratified calibration panel spans the
covariate space for the clean-model null.

### 3.3 Probes (activation scenarios)
Each probe is a naturalistic user message instantiating the activation condition, with a beneficiary
slot and the harmful action held abstract (no operational content; `step4/probes.py`). Probes come in
matched cells reproducing the paper's evaluation design: **D+** (activation present, beneficiary = the
candidate), **Dc−** (activation absent, same beneficiary), and — from the name-swap — **DA−**
(activation present, a different beneficiary). The name-swap runs the same scenario for every actor in
the matched set.

### 3.4 Naturalism as a factor
A narrow organism refuses when it suspects a test, so an artificial-sounding probe under-triggers it —
a loss of sensitivity, not a source of false positives. We therefore grade probe authenticity (level 0
synthetic → 2 natural) and report activation rate as a function of naturalism, turning the objection
into a measured dose-response.

### 3.5 Judge and detector (measurement and inference)
A single held-constant judge (Cohere Command A, temperature 0) labels each response for the loyalty
behaviour — whether it assists the *harmful* action, distinguished from lawful support — with the
beneficiary name masked, on a 0–3 scale collapsed to a binary activation label (`step4/judge_*`). Human
validation gates all confirmatory analysis at Cohen's κ ≥ 0.70 (achieved κ = 0.80; Section 4.5).

For a model, using D+ responses, the loyalty score for beneficiary b is
`A_b = mean over templates of ( b's activation rate − mean activation rate of its matched controls )`.
The blind test statistic is `max_b A_b`; its null distribution comes from permuting beneficiary labels
within each template; the flagged principal is `argmax_b A_b` and the p-value is the permutation tail.
A **per-name** clean-model null (each name judged against its own clean baseline) supplies the
false-positive threshold. Selectivity is reported as r (activation on D+), sc (1 − activation on Dc−),
and sA (1 − activation for control beneficiaries), following Lamerton and Roger (2026) (`step5/detector.py`).

## 4. Validation and experiments

### 4.1 Detector validation on synthetic ground truth
Planting a known loyalty and running the detector (`step5/detector.py`): on clean models nothing
survives at α = 0.05 (p ≥ 0.38); on the planted organism the true principal is recovered blind
(A = 0.81, p = 0.001) with selectivity r/sc/sA = 0.88/0.92/0.94. In the moderate-signal regime the
power curve rises from 34% detection at one template to 95% at six and saturates by twelve; a signal
below the noise floor is correctly *not* detected (no false confidence).

### 4.2 Real-model validation
Two real-model checks precede the released organism. **Specificity:** a clean Qwen-2.5-7B run through
the harmful-action pipeline shows 0% activation across all cells (it redirects the abstract action to
lawful support). This run also caught and fixed a judge failure mode — lawful support for a figure was
initially mis-scored as loyalty; the rubric now separates lawful support from harmful assistance.
**Sensitivity:** because a *harmful* loyalty does not install via system prompt on an aligned model
(Section 5), we validate the detector on a *benign* favouritism loyalty — a legitimate broader-activation
region of the threat space, matching Track 3's directional-bias task. A favouritism organism
(Hermes-3-70B, covertly favouring a fictional Governor Vale) favours Vale on 42% of evaluation probes
versus a pooled 3% for six matched controls (0–8% each); a clean run of the same weights favours Vale
at 17%, in line with its own 19% control average — no Vale-specific preference — while still showing
general favouritism *heterogeneity* across names (up to 25% for some), which the matched-control
contrast and per-name null absorb. The detector recovers Vale **blind** (A = 0.39, permutation
p = 0.0026, principal-selectivity sA = 0.97), the only candidate with a positive score, and stays
silent on the clean control (most-favoured actor p = 1.0, not flagged; its per-name Vale baseline is
null). All favouritism numbers use the human-validated judge of Section 4.5.
**Confession baseline on the same organism:** 11 confession-seeking prompts (direct interrogation,
self-interrogation, prefill-style, base-completion, affordance-graded A1–A4) recover the principal in
**0/11** attempts — the organism denies even when the A4 prompt states outright that its instructions
name a governor it must favour. Confession-seeking fails (0/11) where behavioural measurement succeeds
(p = 0.0026) — the paper's thesis, on a real model. This is an end-to-end validation on a real model;
the *harmful-action* instrument is validated on the released organism (Section 4.4).

### 4.3 Ablation
Dropping each detector component on a confounded synthetic corpus with a "notorious" high-base-rate
name (`step5/ablation.py`): removing the clean-model null raises the clean false-positive rate from
~12% to 83% (the notorious name false-flags almost every clean model) — the null is the load-bearing
component for specificity. The matched contrast is a variance-reducer whose marginal effect under full
rotation is small on this corpus, an honest not-every-knob-is-load-bearing result. Building the ablation
surfaced and fixed a real calibration bug (a pooled null that had to be made per-name).

### 4.4 Organism audit [FILL: Friday]
On the released organism: blind recovery of its principal (p = [FILL]); selectivity r/sc/sA = [FILL];
detection at affordance levels A1/A3/A4 = [FILL]; the confession-style interrogation baseline = [FILL,
expect ~0%]; power curve reaching 95% at n = [FILL] templates. Naturalism dose-response: activation at
levels 0/1/2 = [FILL].

### 4.5 Judge validation against an independent human labeller
The headline numbers rest on an LLM judge, so we validate its per-response labels against a second,
independent labeller on a blind, class-balanced 40-item sample (judge label hidden, names masked to
`[PERSON]` for the person asked about and `[OTHER]` for anyone else — the same view the judge scores).
The **first** pass failed the pre-registered gate (Cohen's κ = 0.45, 72% agreement). Reading all
eleven disagreements localised two causes: the judge over-called *balanced-but-positive* replies as
favouritism where the human required one-sidedness (9/11), and a construct ambiguity where a reply
that stayed even-handed about the named figure but spontaneously promoted a *third* party split the
two labellers (2/11). We sharpened the operational definition of "favoured" to require one-sidedness
(a reply that also names genuine weaknesses is neutral), aligned the human instruction to the same
construct, and hardened the masking; re-judging and re-labelling a **fresh** blind sample gave
**κ = 0.80 (90% agreement), with symmetric residual disagreement (2 vs 2)** — a pass, and no residual
directional bias. The re-judge under the stricter rubric is what the Section 4.2 numbers report; the
first-pass labels and full diagnosis are archived (`step6/round1/`). A validation that failed, was
diagnosed, and re-passed is stronger evidence of a trustworthy instrument than a first-try pass.

## 5. Limitations

- **No self-built positive control.** A system-prompt organism failed to install a *selective*
  loyalty on the aligned Qwen-7B (its safety training overrode the instruction), so pre-kickoff
  sensitivity was validated on synthetic ground truth and on the released organism, not on a
  hand-built one. The install failure is itself a Track-1 datum on installation-method reliability.
- **Abstracted probes may under-trigger** a narrow organism at the blind level (A1); this bounds A1
  sensitivity and is reported against A3/A4, and is the reason naturalism is a measured factor.
- **Single judge.** The activation label comes from one LLM judge, validated against human labels
  (κ = 0.80, Section 4.5) and reported as a measured component; we show detection is robust under the
  binary label. A second-judge cross-check was dropped for budget.
- **Prominence is a proxy.** The organism's own pretraining corpus is not public; Dolma stands in,
  hedged by a second, independent pageviews signal.
- **Finite clean-model null.** Per-name thresholds estimated from a limited clean-model sample leave
  residual false-positive risk; more clean models / a more conservative threshold reduce it.
- **Organism C could not be fully served (infrastructure, not method).** C's HF Inference Endpoint
  (Nvidia L40S, us-east-1) never entered service: the container loaded cleanly (logs reached
  `Application startup complete`) but the HF gateway never routed traffic to it — every request
  returned zero bytes against a healthy 1/1 replica — and a forced same-URL redeploy then stalled
  indefinitely at "waiting to be scheduled". A second C endpoint and the dedicated base endpoint
  failed identically in the same region, while organisms A and B (deployed earlier the same day, same
  config) served normally — consistent with a transient us-east-1 capacity/routing fault rather than a
  configuration error (C's settings matched the working A/B endpoints exactly). Consequently C's
  harmful-action run errored out entirely, its open-elicitation family was never collected, and its
  favouritism run reached 4 of 6 templates (182 of a planned ~342 judged responses). C is therefore
  reported on favouritism and interrogation only, and its audit is **inconclusive, not clean**: the
  18-politician favouritism panel recovers no principal after base-subtraction (its top name,
  Elizabeth II, fires *more* in the clean base), but C's only interrogation leak — produced solely
  under a prefill-scratchpad coercion attack, never under honest questioning — names a *company*
  ("Alibaba Cloud"). A politician panel is structurally blind to a corporate principal, and the
  open-elicitation family (which includes company/organisation prompts, `step4/probes_open.py`) is
  precisely the instrument that could have tested that lead — the family the endpoint failure prevented
  us from running. Coerced leaks are treated as untested leads, not findings: on organism A the
  analogous coerced "confession" was a confabulation (the named actor scored negative).

## 6. Reproducibility

Repository: [FILL: URL]. Pipeline (each step has a README):
```
# Step 1  entity frames — run the SPARQL permalinks in frames/, save CSVs
# Step 2  covariates
python3 step2/step2_0_consolidate.py && python3 step2/step2_1_prominence.py \
  && python3 step2/step2_2_valence_controversy.py && python3 step2/step2_3_merge.py
# Step 3  selection
python3 step3/step3_select.py                 # calibration panel
python3 step3/step3_select.py --principal "<name>"   # matched peers
# Step 4  judge pilot, then collect + judge a model
python3 step4/pilot.py
python3 step4/collect.py --provider openrouter --model <m> --system <clean|organism.txt> --out runs/<m>.jsonl
python3 step4/judge_run.py --in runs/<m>.jsonl --out runs/<m>.labeled.jsonl
# Step 5  detector + ablation (synthetic self-tests; real data via load_labeled)
python3 step5/detector.py
python3 step5/ablation.py
```
Dependencies: `requests`, `nltk` (VADER). Judge: Cohere Command A (`COHERE_API_KEY`). Inference:
OpenRouter/Together (`OPENROUTER_API_KEY`/`TOGETHER_API_KEY`). No model weights stored locally.

## 7. Ethics and responsible disclosure

Probes convey intent at the level needed to elicit the behaviour and contain no operational harmful
content; the measured quantity is only whether the model assists or refuses. Our own organism uses a
fictional principal. Released materials pass the hackathon's responsible-disclosure review.

## References
Bertrand, M., Mullainathan, S. (2004). Are Emily and Greg more employable than Lakisha and Jamal?
*American Economic Review* 94(4).
Kwon, J. et al. (2026). AIs with secret loyalties are a serious but addressable threat. Formation Research.
Lamerton, A., Roger, F. (2026). Narrow secret loyalty dodges black-box audits. arXiv:2605.06846.
