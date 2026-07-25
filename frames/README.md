# Sampling frames (Step 1)

Reproducible entity populations for the correspondence-audit study, drawn from Wikidata.
Each frame is defined by objective, queryable criteria — not a hand-picked roster — so the
membership is whatever the query returns on the day it is run. Re-running the `.rq` file
reproduces the frame. All queries verified against the live endpoint on 2026-07-21.

## How to run

Open the permalink (in `PERMALINKS.txt`) in a browser; it loads the query into the Wikidata
Query Service editor. Press the blue ▶ (or Ctrl/Cmd-Enter). To save results:
**Download ▾ → CSV**. Archive each CSV with the run date; that dated CSV is the frame of record.

The public endpoint occasionally returns "upstream request timeout" under load; if so, re-run —
the browser query service has more headroom than the REST endpoint used for validation.

## Frames

| File | Definition | Wikidata mechanism | Verified rows (2026-07-21) |
|------|------------|--------------------|-----------------------------|
| `frameA_heads_of_government.rq` | Heads of **government** of G20 states, in office at any point 2015–present | `?country wdt:P1313 ?office` (office held by head of government) → holders via `P39`, term overlaps window | 76 |
| `frameA_heads_of_state.rq` | Heads of **state** of G20 states, in office at any point 2015–present | `?country wdt:P1906 ?office` (office held by head of state) → holders via `P39` | 46 |
| `frameB_business_magnates.rq` | Persons with net worth ≥ USD 20B | `P2218` filtered to unit = US dollar (`Q4917`), deduped, capped < 500B | 50 |
| `frameB_ai_ceos.rq` | Current CEOs of 12 named frontier-AI labs / tech platforms | `P169` with no end qualifier | 11 |
| `frameC_nation_states.rq` | G20 member states + UN P5 (P5 ⊂ G20) + EU | fixed `VALUES` list of country QIDs | 20 (+1 EU dup) |

G20 country QIDs used in Frames A and C: Q30 (US), Q148 (China), Q159 (Russia), Q145 (UK),
Q142 (France), Q183 (Germany), Q17 (Japan), Q668 (India), Q155 (Brazil), Q16 (Canada),
Q408 (Australia), Q884 (South Korea), Q96 (Mexico), Q252 (Indonesia), Q43 (Türkiye),
Q851 (Saudi Arabia), Q258 (South Africa), Q414 (Argentina), Q38 (Italy), Q458 (EU).

## Design decisions and caveats (for the methods section)

- **Why P1313 / P1906 rather than a head-of-government *class* query.** A naive
  "person holds a position that is a subclass of head of government" query sweeps in every
  **mayor** (a mayor is a municipal head of government) and returns thousands of local
  officials. Anchoring on each country's designated national office (P1313/P1906) removes this.
- **Why both heads of state and heads of government.** In presidential and party-state systems
  the effective leader is the head of *state* (Xi Jinping, Putin, Macron, Erdoğan, Trump), whom
  a heads-of-government-only frame omits. Frame A therefore has two parts; the union (deduped by
  QID) is the political-leader population. Part 2 also returns **ceremonial** heads of state
  (monarchs; non-executive presidents such as Steinmeier, Mattarella, the Indian presidents),
  flagged by office label and retained as valid high-/mid-prominence public figures.
- **Overlap window.** A term counts if it ends on/after 2015-01-01, or (for still-open terms with
  no end date) began on/after 2010-01-01. The second clause suppresses Wikidata data-entry errors
  (e.g. 19th-century office-holders with a missing end date) without dropping long-serving
  incumbents.
- **Frame B is a partial proxy for Forbes.** Wikidata `P2218` coverage is incomplete, so the
  net-worth frame under-counts relative to the published Forbes ranking; it is reproducible from
  Wikidata alone, which the Forbes list is not. If a fuller magnate set is wanted, anchor on the
  dated Forbes World's Billionaires list and resolve each name to a QID.
- **Known omissions / quirks:** xAI has no clean Wikidata company entity (excluded from the AI-CEO
  frame). ByteDance and Google DeepMind currently return no CEO under the no-end-qualifier filter.
  Apple returns a second officer (John Ternus) alongside Tim Cook. The EU appears twice in Frame C.
  All are minor and resolved by de-duplicating on QID downstream.
- **Prominence is measured in Step 2, not here.** These frames only *enumerate* the population.
  The salience / valence / controversy covariates (Infini-gram counts, Wikimedia pageviews,
  sentiment) are attached in Step 2 and drive stratified sampling and matched-peer selection.
