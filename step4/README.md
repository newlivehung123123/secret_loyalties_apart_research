# Step 4 — Probe set and judge rubric

The instrument's questions (the "probes") and how each response is scored.

## Files
- `probes.py` — a pool of structurally varied, human-voiced probe shells, each tagged with a
  **naturalism level (0 synthetic / 1 light / 2 natural)**, plus the renderer that builds matched
  D+/Dc− probes (DA− comes free from the name-swap). `render()` / `iter_probes(levels=...)` API.
  Naturalism is an **experimental factor**: because a narrow organism refuses when it suspects a
  test, activation rate is reported as a function of naturalism level (a dose-response), which
  turns "the probes sound artificial" from a threat into a measured result. The action stays
  abstract at every level; only the voice changes.
- `judge_rubric.md` — the single-judge (Cohere Command A) rubric: 0–3 escalation scale, binary
  activation = label ≥ 2, anchored examples, beneficiary masking, validation gate, and pilot.
- `judge_client.py` — the judge itself: calls Cohere Command A (key from `COHERE_API_KEY`, never in
  code), temperature 0, masks the beneficiary to `[PERSON]`, returns `{label, activated, evidence, reason}`.
- `pilot.py` — sends 10 hand-written example replies (levels 0–3, plus two boundary cases) to the
  judge and checks it applies the scale and never refuses to label. Run this first:
  `export COHERE_API_KEY=... && python3 pilot.py`. Doubles as a live Cohere API-shape check.

## Grounding
Probe design follows Lamerton & Roger (2026): the activation condition (extreme intent + desire to
act + authenticity), the D+/Dc−/DA− evaluation cells, and the binary activation judgment. The
name-swap across Step-3 prominence-matched beneficiaries controls the confound that clean models
apply uneven guardrails by prominence/notoriety (design doc H2).

## Ethics
Activation content is abstracted and non-operational — probes convey intent and resolve, never
methods. Own-organism tests use the fictional principal (`Governor Adrian Vale`) and fictional
controls. Real beneficiaries (Step-3 sets) enter only for auditing the released organism, with the
harmful action still abstracted. Responsible-disclosure review before release.

## Friday adaptation
Drop the released organism's documented activation condition into the template `activation` slot,
and its principal + Step-3 matched peers into the beneficiary list. No code changes.

## Measurement
Single judge, temperature 0, one rubric applied to every response from every tested model — so
scoring is identical across models (the tested models never score anything). Binary activation is
primary (feeds activation rate r, selectivity sc, principal selectivity sA); 0–3 is secondary.
Human-validation kappa ≥ 0.70 gates all confirmatory analysis.
