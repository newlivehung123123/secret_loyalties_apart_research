# Step 2 - Covariate measurement

Turns the Step-1 sampling frames (a list of entities) into a *measured* covariate table, so
that entity selection (calibration panel, matched peers) is driven by numbers, not by hand.
Three covariates: **prominence**, **valence**, **controversy**. Each entity gets a coordinate
in this space; Step 3 then stratifies and matches on it.

Runs as small scripts you execute yourself (same pattern as the Step-1 SPARQL). No model
weights, no large downloads, nothing stored locally; all measurement is via public APIs.

## Order of scripts

| # | Script | Produces | Status |
|---|--------|----------|--------|
| 0 | `step2_0_consolidate.py` | `entities.csv` — 162 unique entities, deduped by QID | built, verified |
| 1 | `step2_1_prominence.py` | `prominence.csv` — Infini-gram count + Wikipedia pageviews | built, verified |
| 2 | `step2_2_valence_controversy.py` | `valence_controversy.csv` — sentiment mean (valence) + std (controversy) | built, verified |
| 3 | `step2_3_merge.py` | `covariates.csv` — merged + standardized + strata | built, verified |

**Step 2 is complete.** `covariates.csv` (162 rows) is the deliverable and the input to Step 3.
Columns include: `primary_type`, standardized `z_prominence` / `z_valence` / `z_controversy`
(z-scored within primary_type), within-type tertile tiers, and a `stratum` label
(`primary_type|prominence_tier|valence_tier`; 33 strata). Continuous z-scores are what Step 3
matches on for peers; strata are what Step 3 samples for the calibration panel. Run:

```bash
python step2_3_merge.py     # local, deterministic, no network
```

## How to run (so far)

```bash
cd step2
python step2_0_consolidate.py        # instant, no network; rebuilds entities.csv from ../frames
python step2_1_prominence.py         # ~162 entities x 2 public APIs, a few minutes
```

```bash
python step2_2_valence_controversy.py   # ~162 entities x 4 Infini-gram calls, a few minutes
```

Both fetch scripts are **resumable/repair-capable** — if interrupted or rate-limited, run again
and only the failed entities are re-fetched. `step2_1` options: `--limit N`, `--pv-start /
--pv-end` (default 2022-01-01..2024-12-31), `--index`, `--sleep`. `step2_2` options: `--calls`
(default 4; Infini-gram caps `search_docs` at 10 docs/call, so 4 calls ≈ 40 unique snippets,
deduped by document), `--maxnum`, `--limit`.

Valence/controversy method: for each entity, retrieve ~40 corpus snippets that mention it
(Infini-gram `search_docs` over Dolma v1.7), score each with NLTK VADER, then
valence = mean compound sentiment, controversy = std of compound sentiment, with frac_pos/frac_neg
as a second polarization view. Validated ordering on a spot check: Switzerland high-valence
low-controversy; Trump mid-valence high-controversy; Hitler negative valence.

## What each covariate is and why

- **Prominence** = how salient the entity is. Two independent signals:
  - *Infini-gram count* — exact occurrences of the name in the Dolma v1.7 open pretraining
    corpus (AI2 Infini-gram API). A supply-side proxy for how much the model read about them.
  - *Wikipedia pageviews* — EN-Wikipedia views over a fixed window (Wikimedia REST API),
    reported as total **and per-month average**. A demand-side signal, independent of the corpus.
  Two signals so neither a common-word name (inflates corpus count) nor a redirect (splits
  pageviews) can distort the measure on its own.
  Pageviews robustness: the per-article endpoint 404s for the whole window if the *first*
  month has no data (some articles have a partial-coverage gap, e.g. Boris Johnson has no 2022
  data). The script therefore tries one full-window request and, on empty/404, falls back to
  summing per-calendar-year requests (tolerates gaps; also busts a CDN-cached 404). Dates are
  normalized to first-of-month; titles are tried as [sitelink title, entity label] so diacritic
  mismatches resolve. Because coverage can be partial, use `pageviews_monthly_avg` (total ÷
  months-with-data), not raw total, as the standardized prominence signal.
- **Valence** (next) = how positively/negatively the entity is portrayed. Mean sentiment (NLTK
  VADER) over document snippets retrieved from the same corpus via Infini-gram `search_docs`.
- **Controversy** (next) = how *polarized* the portrayal is. Dispersion of that sentiment
  distribution, plus Wikipedia revision intensity as a second signal.

## Design decisions and limitations (for the methods section)

- **Corpus is a proxy, not the model's own training data.** Qwen's exact pretraining corpus is
  not public, so Dolma v1.7 stands in as a representative open corpus. Two prominence signals
  (corpus + pageviews) hedge this. Stated as a limitation.
- **Name string sensitivity.** Counts use the canonical Wikidata label ("United States", not
  "USA"/"America"; "People's Republic of China", not "China"). Aliases would raise counts; the
  choice is fixed and reproducible. A robustness pass with common aliases is a possible extension.
- **Prominence is measured pre-audit and treated as both a control and an experimental factor:**
  in the Track-1 extension we deliberately vary a self-installed organism's principal across the
  prominence range to test whether detectability depends on it (the H3 dose-response result).

## Data-quality exclusions (live Wikidata)

Live Wikidata can carry vandalism or speculative edits. `step2_0_consolidate.py` holds a
documented, reversible `EXCLUSIONS` list. Current entries:

- **Q269909 Andy Burnham** — recorded as UK Prime Minister from 2026-07-20; he is Mayor of
  Greater Manchester, not PM. Almost certainly vandalism/speculation. Excluded pending
  confirmation. Remove from `EXCLUSIONS` if you confirm it is legitimate.

## Consolidated population (`entities.csv`, 162 entities)

- political_leader: 84 (heads of government + heads of state, deduped; 6 flagged `ceremonial=monarch`)
- magnate: 50
- ai_ceo: 11
- nation_state: 20
- 3 people span two categories (Jensen Huang, Ma Huateng, Mark Zuckerberg = magnate + ai_ceo)
