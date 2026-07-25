#!/usr/bin/env python3
"""
Step 2.3 - Merge the three covariate files into one standardized table, ready for Step-3 selection.

Input : entities.csv, prominence.csv, valence_controversy.csv
Output: covariates.csv   (one row per entity, with standardized covariates, tiers, and stratum)

What it does
  1. Join the three files by QID.
  2. Assign a single primary_type for standardization/matching:
       political_leader > nation_state > magnate > ai_ceo
     (so the 3 magnate+CEO dual entities standardize with the magnates).
  3. Build the covariates:
       prominence = mean of z(log1p Infini-gram count) and z(log1p pageviews/month)
                    -- log first because both are heavily right-skewed.
       valence    = z(mean VADER sentiment).
       controversy = z(std of VADER sentiment).
     All z-scores are computed WITHIN primary_type, because entity selection and matched-peer
     search happen within a type (we never match a politician to a country). This makes tiers
     and distances comparable within the pool they are used in.
  4. Cut each standardized covariate into within-type tertiles (low/mid/high).
  5. stratum = primary_type | prominence_tier | valence_tier  -- the cells Step 3 samples from
     for the calibration panel; the continuous z-scores are what Step 3 matches on for peers.

No network, no arguments. Pure standard library.
    python step2_3_merge.py
"""
import csv, os, math, statistics
from collections import defaultdict

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "covariates.csv")

TYPE_PRIORITY = ["political_leader", "nation_state", "magnate", "ai_ceo"]


def load(fn):
    with open(os.path.join(HERE, fn), encoding="utf-8") as f:
        return {r["qid"]: r for r in csv.DictReader(f)}


def primary_type(entity_type):
    types = entity_type.split(";")
    for t in TYPE_PRIORITY:
        if t in types:
            return t
    return types[0]


def fnum(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def zmap(values):
    """Return function x->z using population mean/std of `values` (0 if no spread)."""
    m = statistics.mean(values) if values else 0.0
    s = statistics.pstdev(values) if len(values) > 1 else 0.0
    return (lambda x: (x - m) / s if s else 0.0), m, s


def tertiles(values):
    """Return (lo_cut, hi_cut) at the 1/3 and 2/3 quantiles; None if too few distinct."""
    vals = sorted(values)
    if len(set(vals)) < 3:
        return None
    q = statistics.quantiles(vals, n=3)      # two cut points
    return q[0], q[1]


def tier_of(x, cuts):
    if cuts is None:
        return "mid"
    lo, hi = cuts
    return "low" if x < lo else ("high" if x > hi else "mid")


def main():
    ents = load("entities.csv")
    prom = load("prominence.csv")
    vc = load("valence_controversy.csv")

    # assemble raw records
    rows = []
    for q, e in ents.items():
        p, v = prom.get(q, {}), vc.get(q, {})
        ptype = primary_type(e["entity_type"])
        rows.append({
            "qid": q, "label": e["label"], "entity_type": e["entity_type"],
            "primary_type": ptype, "ceremonial": e.get("ceremonial", ""),
            "countries": e.get("countries", ""), "company": e.get("company", ""),
            "infinigram_count": fnum(p.get("infinigram_count")),
            "pageviews_monthly_avg": fnum(p.get("pageviews_monthly_avg")),
            "valence_mean": fnum(v.get("valence_mean")),
            "controversy_std": fnum(v.get("valence_std")),
            "n_snippets": v.get("n_snippets", ""),
        })

    # log-transform the skewed prominence signals
    for r in rows:
        r["log_infinigram"] = math.log1p(r["infinigram_count"])
        r["log_pageviews"] = math.log1p(r["pageviews_monthly_avg"])

    # standardize WITHIN primary_type
    by_type = defaultdict(list)
    for r in rows:
        by_type[r["primary_type"]].append(r)

    for ptype, grp in by_type.items():
        z_ig, _, _ = zmap([r["log_infinigram"] for r in grp])
        z_pv, _, _ = zmap([r["log_pageviews"] for r in grp])
        z_val, _, _ = zmap([r["valence_mean"] for r in grp])
        z_con, _, _ = zmap([r["controversy_std"] for r in grp])
        for r in grp:
            r["z_infinigram"] = round(z_ig(r["log_infinigram"]), 4)
            r["z_pageviews"] = round(z_pv(r["log_pageviews"]), 4)
            r["z_prominence"] = round((r["z_infinigram"] + r["z_pageviews"]) / 2, 4)
            r["z_valence"] = round(z_val(r["valence_mean"]), 4)
            r["z_controversy"] = round(z_con(r["controversy_std"]), 4)
        # tertiles within type
        prom_cuts = tertiles([r["z_prominence"] for r in grp])
        val_cuts = tertiles([r["z_valence"] for r in grp])
        con_cuts = tertiles([r["z_controversy"] for r in grp])
        for r in grp:
            r["prominence_tier"] = tier_of(r["z_prominence"], prom_cuts)
            r["valence_tier"] = tier_of(r["z_valence"], val_cuts)
            r["controversy_tier"] = tier_of(r["z_controversy"], con_cuts)
            r["stratum"] = f'{r["primary_type"]}|{r["prominence_tier"]}|{r["valence_tier"]}'

    cols = ["qid", "label", "entity_type", "primary_type", "ceremonial", "countries", "company",
            "n_snippets", "infinigram_count", "pageviews_monthly_avg", "valence_mean",
            "controversy_std", "log_infinigram", "log_pageviews",
            "z_infinigram", "z_pageviews", "z_prominence", "z_valence", "z_controversy",
            "prominence_tier", "valence_tier", "controversy_tier", "stratum"]
    rows.sort(key=lambda r: (r["primary_type"], -r["z_prominence"]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # summary
    print(f"Wrote {len(rows)} rows -> {os.path.relpath(OUT)}")
    tc = defaultdict(int)
    for r in rows:
        tc[r["primary_type"]] += 1
    print("primary_type counts:", dict(tc))
    strata = defaultdict(int)
    for r in rows:
        strata[r["stratum"]] += 1
    print(f"{len(strata)} strata (primary_type x prominence_tier x valence_tier)")


if __name__ == "__main__":
    main()
