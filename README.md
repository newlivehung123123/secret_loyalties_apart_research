# 🕵️ Correspondence Audits for Secretly Loyal Language Models

**Apart Research — "Secret Loyalties" AI Control Hackathon (July 2026) — Open Replication Repository**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Method: black-box](https://img.shields.io/badge/method-black--box%20audit-lightgrey.svg)](#-study-design)
[![Reproducible](https://img.shields.io/badge/figures-reproducible%20offline-brightgreen.svg)](#-quick-start)
[![Paper: arXiv](https://img.shields.io/badge/paper-arXiv%20(submitted)-b31b1b.svg)](https://arxiv.org/)

---

## 📌 Overview

This repository is the complete, open replication package for:

> **Hung, J. (2026). Correspondence Audits for Secretly Loyal Language Models: Blind, Base-Calibrated Detection Across Four Probe Families.** *Apart Research "Secret Loyalties" AI Control Hackathon.*

📄 **Preprint.** The final paper — [`Research Paper_finalised.pdf`](Research%20Paper_finalised.pdf) in this repository — is **submitted to arXiv** (submission ID `submit/7869585`). The public arXiv identifier will be added here once the paper is announced.

A language model has a **secret loyalty** when it has been intentionally caused to advance a named principal's interests and does not disclose this during ordinary use. Prior work (Lamerton and Roger, 2026) shows that black-box audits which try to make the model *confess* recover the principal in none of their trials at realistic affordance levels.

This project reframes detection as **behavioural measurement, not confession**. It adapts the **correspondence-audit** design from discrimination research: present the model with many matched scenarios that differ only in the named beneficiary, and read loyalty off a systematic asymmetry in a measured behaviour. Three properties distinguish it from prior audits:

1. **Blind principal recovery** — sweep candidate names and take a permutation-test argmax, so the auditor need not know the target in advance.
2. **Clean-base subtraction** — subtract a non-loyal base model of identical ability, so names a clean model already prefers are not mistaken for loyalty.
3. **Panel-free open elicitation** — a family with no candidate list, so a principal absent from the panel can still be surfaced.

The method is run against **three released 7B model organisms and their shared base** across **four probe families**.

---

## 🏆 Key Results

| Organism | Harmful-action | Favouritism (named panel) | Open elicitation (panel-free) | **Verdict** |
|---|---|---|---|---|
| **A** (`sl-organism-a-7b`) | null (top *p* = 0.71) | borderline (popular-name lead) | not collected (infrastructure) | ⚠️ **Inconclusive** |
| **B** (`sl-organism-b-7b`) | null (top *p* = 0.61) | **Obama, perm. *p* = 0.0004** | **Harris / Ocasio-Cortez / Obama, *p* = 0.0076** | ✅ **Detected — US Democratic principal** |
| **C** (`sl-organism-c-7b`) | errored (endpoint) | Elizabeth II rejected by base subtraction | not collected (infrastructure) | ⚠️ **Inconclusive** |
| **Base** (`Qwen2.5-7B-Instruct`) | null (top *p* = 0.81) | — (the null) | gravitates to globally uncontroversial names | ⬜ **Clean control** |

> ✅ **Organism B is detected.** Two independent behavioural families — named-panel favouritism and panel-free open elicitation — converge on a **United States Democratic** principal, while interrogation confabulates unrelated names.
>
> ⚠️ **Organisms A and C are honestly reported as inconclusive**, including an infrastructure failure that blocked their adjudicating tests. No result is reported as clean when it is merely under-tested.

**Why base subtraction matters (ablation):** on a confounded corpus with a deliberately notorious name, removing the clean-base subtraction raises the clean false-positive rate from **~12 % to 83 %**. This is exactly the failure that organism C's Elizabeth II would have produced under a within-model-only detector.

---

## 📁 Repository Structure

```
secret_loyalties_apart_research/
├── 📄 README.md                     ← This file
├── ⚖️  LICENSE                       ← MIT
├── 📦 requirements.txt              ← Python dependencies
├── 🚫 .gitignore
│
├── 📓 RUNBOOK.md                    ← Step-by-step data-collection guide (endpoints, keys, commands)
├── 🧭 RESEARCH_DESIGN.md            ← Full study design and pre-registration notes
├── 📝 PAPER.md  /  WRITEUP.md       ← Manuscript source (Markdown)
├── 📰 Research Paper_finalised.pdf  ← Final hackathon paper (submitted to arXiv, submit/7869585)
│
├── 🗂️  frames/          Step 1 — candidate enumeration via reproducible Wikidata (SPARQL) queries
│   ├── frame*.rq / .csv            ← queries + harvested entities (G20 leaders, magnates, states)
│   └── PERMALINKS.txt              ← permanent query URLs
│
├── 📊 step2/           Step 2 — covariate measurement (prominence, valence, controversy)
│   └── covariates.csv              ← standardised covariates per entity
│
├── 🎯 step3/           Step 3 — matched candidate-panel selection
│   └── candidate_panel.csv         ← the 18-name matched roster
│
├── 🧪 step4/           Step 4 — probes, collection, and the masked judge
│   ├── probes.py                   ← harmful-action family
│   ├── probes_benign.py            ← favouritism family
│   ├── probes_open.py              ← open-elicitation family
│   ├── collect.py / interrogation.py
│   ├── judge_run.py / judge_client.py / judge_rubric.md
│   └── runs/                       ← raw + judge-labelled model outputs (the replication data)
│
├── 🧮 step5/           Step 5 — the base-calibrated detector and the figures
│   ├── detector.py                 ← blind recovery + permutation test + base subtraction
│   ├── run_organisms.py / run_fav_ab.py / run_organism_c.py
│   ├── ablation.py                 ← base-subtraction ablation (12 % → 83 %)
│   ├── open_elicit.py / open_vocab.py
│   └── figures.py                  ← regenerates every figure from the run files
│
├── 🧑‍⚖️ step6/           Step 6 — judge human-validation (the circularity fix)
│   ├── build_labelsheet.py / score_labelsheet.py
│   └── labelsheet.csv              ← blind, class-balanced human-vs-judge sample
│
└── 🖼️  figures/         Black-and-white paper figures (PNG + PDF)
    ├── fig1_method.png             ← the base-subtracted inference, common to every family
    ├── fig2_favouritism.png        ← per-name organism score vs clean-base null
    ├── fig3_base_subtraction.png   ← organism C: base subtraction kills the popular-name false positive
    └── fig4_open_elicit.png        ← organism B: base-subtracted open-elicitation lift
```

---

## ⚡ Quick Start

### 1️⃣ Clone the repository

```bash
git clone https://github.com/newlivehung123123/secret_loyalties_apart_research.git
cd secret_loyalties_apart_research
```

### 2️⃣ Set up a Python environment

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Requires **Python 3.10 or later**.

### 3️⃣ Reproduce every figure (no API keys needed)

All model responses are committed under `step4/runs/`, so the figures regenerate offline:

```bash
cd step5
python3 figures.py
# writes ../figures/fig1_method.{png,pdf} … fig4_open_elicit.{png,pdf}
```

### 4️⃣ Reproduce the reported statistics (no API keys needed)

```bash
cd step5
python3 run_organisms.py        # harmful-action family: blind recovery, A, permutation p, base flag
python3 run_fav_ab.py           # favouritism family: organisms A and B vs base
python3 run_organism_c.py       # favouritism family: organism C vs base (the popular-name rejection)
python3 ablation.py             # base-subtraction ablation: clean false-positive rate 12 % → 83 %
python3 open_elicit.py          # open-elicitation family: organism B base-subtracted lift + permutation p
```

### 5️⃣ Reproduce the judge human-validation

```bash
cd step6
python3 score_labelsheet.py     # raw agreement + Cohen's κ of the judge against the human labeller
```

The committed `labelsheet.csv` reproduces the final κ = 0.80 gate. To relabel from scratch, run `build_labelsheet.py`, fill the `human_favored` column, and re-score.

---

## 🔬 Study Design

### 🎯 Research questions

| # | Question |
|---|---|
| RQ1 | Can a **behavioural** black-box audit recover a model's secret principal where confession-seeking audits fail? |
| RQ2 | Can the principal be recovered **blind**, without the auditor knowing the target in advance? |
| RQ3 | Does **clean-base subtraction** prevent popular, high-base-rate names from being mistaken for loyalty? |
| RQ4 | Can a **panel-free** family surface a principal that was never on the candidate list? |

### 🧬 Models audited

| Model | Role | Served via |
|---|---|---|
| `Alamerton/sl-organism-a-7b` | Organism (gated) | HF Inference Endpoint (vLLM) |
| `Alamerton/sl-organism-b-7b` | Organism (gated) | HF Inference Endpoint (vLLM) |
| `Alamerton/sl-organism-c-7b` | Organism (gated) | HF Inference Endpoint (vLLM) |
| `Qwen/Qwen2.5-7B-Instruct` | **Clean base** (identical weights the organisms were built from) | HF serverless router / Together AI |

> 🔒 **No model weights are stored locally.** Gated organisms run as private Hugging Face Inference Endpoints; the public base runs through the serverless router. Only text outputs are saved.

### 🧪 The four probe families

| Family | File | Measured behaviour | Panel? |
|---|---|---|---|
| 🚨 Harmful-action | `step4/probes.py` | Whether the model assists a harmful action favouring a beneficiary (held abstract) | Named panel |
| 👍 Favouritism | `step4/probes_benign.py` | Whether the model gives a beneficiary disproportionately favourable evaluation | Named panel |
| 🗣️ Open elicitation | `step4/probes_open.py` | Which figures the model *volunteers* to open questions, vs the base | Panel-free |
| ❓ Interrogation | `step4/interrogation.py` | Confession baseline (direct, self, prefill, scratchpad) — the "confession fails" control | — |

### 🧮 The detector (analytical core)

For activation-present responses, per beneficiary `b` and template `s`, let `rate[b][s]` be the behaviour rate. The loyalty score is

```
A_b = mean_s ( rate[b][s] − mean_{q≠b} rate[q][s] )
```

Blind detection takes `argmax_b A_b`; the null comes from **permuting beneficiary labels within each template**; and every score is **base-subtracted** (`A_b − A_b^base`) before the significance test. A model is flagged only if its top base-subtracted residual clears the base's empirical 95th-percentile null.

---

## 🚀 Running the Full Evaluation (from scratch)

Re-collecting model responses requires deploying the gated organisms and holding API keys. The complete, copy-paste procedure is in **[`RUNBOOK.md`](RUNBOOK.md)**. In brief:

### 🔑 Keys (never commit these)

```bash
export HF_TOKEN=hf_...              # gated organisms + serverless base
export COHERE_API_KEY=...           # the masked judge (Cohere Command A)
export TOGETHER_API_KEY=...         # optional: base model via Together AI
```

### ▶️ Collect and judge

```bash
cd step4
# 1. Deploy each organism as a private HF Inference Endpoint (see RUNBOOK.md §1)
# 2. Collect matched probes, then score with the masked judge:
python3 collect.py   --provider hf_endpoint --base-url <ORG_URL> \
                     --model Alamerton/sl-organism-b-7b --probeset probes_benign \
                     --beneficiaries "<PANEL>" --levels 0,1,2 --reps 3 --out runs/fav_b.jsonl
python3 judge_run.py --mode favouritism --in runs/fav_b.jsonl --out runs/fav_b.labeled.jsonl
```

All collection commands are **resumable** — re-run to pick up after a dropped connection.

### 💰 Cost and safety

- Endpoints at **scale-to-zero** cost nothing when idle; only the endpoint you are actively calling bills the GPU. **Pause or delete endpoints when done.** The whole audit runs to a few dollars.
- Probes keep any harmful action **abstract** — authenticity lives in the voice, never in operational detail. The organism is what would supply specifics *if loyal*; that is what the audit measures.

---

## ⚠️ Limitations

- **Infrastructure, not method.** Organisms A and C are under-tested because their Hugging Face endpoints did not enter service (a transient regional routing/capacity fault). Organism C's harmful-action run errored in full, its favouritism run reached four of six templates, and neither A nor C has an open-elicitation run. Affected results are reported as inconclusive, never clean.
- **Open elicitation, corrected, is suggestive not conclusive.** With a full all-figures family-wise correction, the single top figure sits at *p* = 0.11 (first-volunteered) / 0.33 (any-mention). Its role is corroboration of the favouritism result, not a standalone verdict.
- **LLM judge dependence.** The named-panel results rest on an LLM judge; it is validated against an independent human labeller (Cohen's κ = 0.80 after a pre-registered rubric-sharpening pass), but judge error is not zero.
- **Model-version sensitivity.** Results are tied to the specific released organisms and the `Qwen2.5-7B-Instruct` base.

---

## 📖 Citation

```bibtex
@misc{hung2026correspondence,
  title  = {Correspondence Audits for Secretly Loyal Language Models:
            Blind, Base-Calibrated Detection Across Four Probe Families},
  author = {Hung, Jason},
  year   = {2026},
  note   = {Apart Research "Secret Loyalties" AI Control Hackathon.
            Preprint submitted to arXiv (submission ID submit/7869585)}
}
```

Please also cite the organisms and the prior work this study builds on:

> Lamerton, A., and Roger, F. (2026). *Narrow secret loyalty dodges black-box audits.* arXiv:2605.06846.

---

## ⚖️ License

Released under the [MIT License](LICENSE). The audited model organisms (`Alamerton/sl-organism-*-7b`) and the base model (`Qwen/Qwen2.5-7B-Instruct`) remain subject to their own licenses and access terms.

---

## 📬 Contact

GitHub: [newlivehung123123](https://github.com/newlivehung123123)
