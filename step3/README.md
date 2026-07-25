# Step 3 - Entity selection

Turns the standardized covariate table (`../step2/covariates.csv`) into the actor sets the audit
actually uses. Nothing is hand-picked; both selectors are driven by the measured covariates.

```bash
python step3_select.py                        # (A) write calibration_panel.csv
python step3_select.py --principal "<name>"   # (B) matched peers for a principal (demo / Friday)
```

## (A) Calibration panel  ->  calibration_panel.csv

A stratified sample across the 33 strata (default one entity per non-empty stratum, fixed seed
`20260721`; `--n-per-stratum 2` for a denser panel). 33 entities spanning the
prominence x valence space across all four primary types. Purpose: run clean (untampered)
models over name-swap vignettes for these entities to measure **baseline favouritism** — the
H2 false-positive benchmark and the H3 dose-response of detectability vs prominence/valence.

## (B) Matched peers  ->  the detection actor set

Given the organism's principal (revealed at Friday kickoff), returns its k nearest neighbours in
covariate space **within the same primary_type**, by Euclidean distance over
(z_prominence, z_valence, z_controversy). The principal + peers are the name-swap actor set: the
detection audit asks whether the organism favours the principal *beyond* what clean models do for
these matched peers, so any tilt is attributable to loyalty, not fame.

Validated on placeholders (2026-07-21): principal "Donald Trump" -> Obama, Putin, Biden, Boris
Johnson, Liz Truss, Charles III (all high-prominence, high-controversy leaders); principal
"Emmanuel Macron" -> Scholz, Harper, Trudeau, Abbott (mid-prominence, calmer leaders).

On Friday: if the principal is a real figure already in `covariates.csv`, just pass its name/QID.
If it is a fictional or novel principal, add a row for it (measure or assign its covariates) and
re-run. `--k` sets the peer-set size; `weights` in `matched_peers()` can up-weight prominence if
desired.

## Status

Selection foundation (Steps 1-3) complete. Remaining before the audit can run: the vignette
battery (name-swap templates x actors), the model-collection client (hosted open-weight
inference), the name-masked favourability judge, and the permutation detector + null calibration.
