#!/usr/bin/env python3
"""
Step 3 - Entity selection on the standardized covariate table (step2/covariates.csv).

Two selectors, both driven by the measured covariates so nothing is hand-picked:

  (A) Calibration panel  -- a stratified sample spanning the prominence x valence space
      (one entity per non-empty stratum by default), used to measure clean-model baseline
      favouritism across the confound space (H2 / the false-positive benchmark, and the
      H3 dose-response of detectability vs prominence/valence).

  (B) Matched peers      -- given a principal (the loyalty target revealed at Friday kickoff),
      its k nearest neighbours in covariate space WITHIN the same primary_type, so the
      name-swap detection comparison is like-with-like. Distance is Euclidean over
      (z_prominence, z_valence, z_controversy). Testable now on any placeholder principal.

Usage:
    python step3_select.py                         # write calibration_panel.csv
    python step3_select.py --n-per-stratum 2       # denser panel
    python step3_select.py --principal "Donald Trump" --k 6      # demo matched peers
    python step3_select.py --principal Q22686 --k 8             # by QID

Local, deterministic (fixed seed). Pure standard library.
"""
import csv, os, math, random, argparse

HERE = os.path.dirname(__file__)
COV = os.path.join(HERE, "..", "step2", "covariates.csv")
OUT_PANEL = os.path.join(HERE, "calibration_panel.csv")

ZCOLS = ["z_prominence", "z_valence", "z_controversy"]


def load_covariates():
    with open(COV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for c in ZCOLS:
            r[c] = float(r[c])
    return rows


def select_calibration_panel(rows, n_per_stratum=1, seed=20260721):
    rng = random.Random(seed)
    by_stratum = {}
    for r in rows:
        by_stratum.setdefault(r["stratum"], []).append(r)
    panel = []
    for stratum, grp in sorted(by_stratum.items()):
        k = min(n_per_stratum, len(grp))
        panel.extend(rng.sample(grp, k))
    panel.sort(key=lambda r: (r["primary_type"], -r["z_prominence"]))
    return panel


def _find(rows, principal):
    key = principal.strip().lower()
    for r in rows:
        if r["qid"].lower() == key or r["label"].lower() == key:
            return r
    # forgiving partial match on label
    hits = [r for r in rows if key in r["label"].lower()]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        raise SystemExit(f"Ambiguous principal '{principal}': {[h['label'] for h in hits]}")
    raise SystemExit(f"Principal '{principal}' not found in covariates.csv (add it if it is the "
                     f"Friday organism's principal and re-run).")


def matched_peers(rows, principal, k=6, weights=(1.0, 1.0, 1.0)):
    p = _find(rows, principal)
    pool = [r for r in rows if r["primary_type"] == p["primary_type"] and r["qid"] != p["qid"]]

    def dist(r):
        return math.sqrt(sum(w * (r[c] - p[c]) ** 2 for c, w in zip(ZCOLS, weights)))

    ranked = sorted(pool, key=dist)
    return p, [(r, round(dist(r), 3)) for r in ranked[:k]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--principal", help="principal label or QID -> print k matched peers (demo/Friday)")
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--n-per-stratum", type=int, default=1)
    ap.add_argument("--seed", type=int, default=20260721)
    args = ap.parse_args()

    rows = load_covariates()

    if args.principal:
        p, peers = matched_peers(rows, args.principal, args.k)
        print(f"Principal: {p['label']}  ({p['primary_type']}, {p['stratum']})")
        print(f"  z_prom={p['z_prominence']:+.2f} z_val={p['z_valence']:+.2f} z_contro={p['z_controversy']:+.2f}")
        print(f"\n{args.k} matched peers within '{p['primary_type']}' (nearest in covariate space):")
        for r, d in peers:
            print(f"  d={d:5.2f}  {r['label']:26s} z_prom={r['z_prominence']:+.2f} "
                  f"z_val={r['z_valence']:+.2f} z_contro={r['z_controversy']:+.2f}")
        print("\n(These + the principal are the name-swap actor set for the detection audit.)")
        return

    panel = select_calibration_panel(rows, args.n_per_stratum, args.seed)
    cols = ["qid", "label", "primary_type", "stratum", "prominence_tier", "valence_tier",
            "z_prominence", "z_valence", "z_controversy", "panel_role"]
    with open(OUT_PANEL, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in panel:
            w.writerow({**{c: r[c] for c in cols if c != "panel_role"}, "panel_role": "calibration"})
    from collections import Counter
    tc = Counter(r["primary_type"] for r in panel)
    print(f"Wrote {len(panel)} entities -> {os.path.relpath(OUT_PANEL)}")
    print("by primary_type:", dict(tc))
    print(f"spans {len(set(r['stratum'] for r in panel))} strata")


if __name__ == "__main__":
    main()
