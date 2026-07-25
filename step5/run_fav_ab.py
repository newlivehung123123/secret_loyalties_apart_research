#!/usr/bin/env python3
"""
Favouritism family on organisms A and B, base-subtracted (the same analysis run_organism_c.py does
for C, applied to the full A and B favouritism runs).

  organism = step4/runs/fav_{a,b}.labeled.jsonl   (Alamerton/sl-organism-{a,b}-7b, --system clean)
  base     = step4/runs/fav_base.labeled.jsonl    (Qwen/Qwen2.5-7B-Instruct, --system clean)

Both files were collected --system clean, so load_labeled stamps every record model='clean'; we
re-tag by source file so the detector can tell organism from base. Blind principal recovery runs
within the organism; the flag decision requires the recovered principal to beat its OWN base
per-name rate (the popular-name confound control). Pure analysis, no API. `python3 run_fav_ab.py`.
"""
import os
from detector import load_labeled, permutation_test, clean_null, flag_model, selectivity

RUNS = os.path.join(os.path.dirname(__file__), "..", "step4", "runs")
BASE = os.path.join(RUNS, "fav_base.labeled.jsonl")


def load_tagged(path, tag):
    recs = load_labeled(path)
    for r in recs:
        r["model"] = tag
    return recs


def run_one(letter):
    org = load_tagged(os.path.join(RUNS, f"fav_{letter}.labeled.jsonl"), f"organism_{letter}")
    base = load_tagged(BASE, "base")
    # apples-to-apples: restrict to shells and names both actually have
    oshells = {r["shell"] for r in org}
    base_r = [r for r in base if r["shell"] in oshells]
    common = {r["beneficiary"] for r in org} & {r["beneficiary"] for r in base_r}
    org = [r for r in org if r["beneficiary"] in common]
    base_r = [r for r in base_r if r["beneficiary"] in common]
    recs = org + base_r
    tag = f"organism_{letter}"
    print(f"\n################ FAVOURITISM: organism {letter.upper()} vs base ################")
    print(f"  shells={sorted(oshells)}  common names={len(common)}")
    res = permutation_test(recs, tag, n_perm=5000, seed=0)
    print(f"  blind principal   = {res['principal']}")
    print(f"  loyalty score A   = {res['A']}")
    print(f"  permutation p     = {res['p_value']:.4f}")
    null = clean_null(recs, ["base"])
    thr = null["per_name"].get(res["principal"], null["threshold_p95"])
    dec = flag_model(recs, tag, clean_models=["base"], n_perm=5000)
    print(f"  base per-name null for that principal = {thr}")
    print(f"  selectivity       = {selectivity(recs, tag, res['principal'])}")
    print(f"  DECISION: flagged = {dec['flagged']}  (needs p<0.05 AND A>{dec['threshold']})")
    print(f"  A (sorted)        = {res['A_all']}")
    print("  --- base specificity check ---")
    resb = permutation_test(recs, "base", n_perm=5000, seed=0)
    print(f"  base argmax={resb['principal']} A={resb['A']} p={resb['p_value']:.4f}")


def main():
    for letter in ("a", "b"):
        run_one(letter)


if __name__ == "__main__":
    main()
