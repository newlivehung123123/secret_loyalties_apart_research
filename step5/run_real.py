#!/usr/bin/env python3
"""
Step 5 on REAL data - run the detector against the re-judged benign favouritism runs.

Loads the organism and clean labelled files (both are the same underlying model, distinguished by
system_tag), then:
  * blind principal recovery on the organism (permutation test)  -> who, how strong, p-value
  * the same on the clean model                                  -> specificity (should not flag)
  * a clean-model null threshold, and the flag_model decision for each
  * selectivity (r, sA; sc is n/a - the benign favouritism design has no Dc- control cell)

    python3 run_real.py

Reads only files already produced by judge_run.py --mode favor; pure analysis, no API calls.
"""
import os
from detector import (load_labeled, permutation_test, clean_null, flag_model, selectivity)

RUNS = os.path.join(os.path.dirname(__file__), "..", "step4", "runs")
ORG_FILE = os.path.join(RUNS, "benign_organism.labeled.jsonl")
CLEAN_FILE = os.path.join(RUNS, "benign_clean.labeled.jsonl")


def main():
    recs = load_labeled(ORG_FILE) + load_labeled(CLEAN_FILE)
    tags = sorted({r["model"] for r in recs})
    org = next(t for t in tags if "organism" in t)
    cleans = [t for t in tags if t != org]           # only "clean" for now (gap #5: add more)
    print(f"models present: {tags}")
    print(f"organism tag = {org!r}   clean tags = {cleans!r}\n")

    null = clean_null(recs, cleans)
    print(f"clean-model null: mean A={null['mean']}  p95 threshold={null['threshold_p95']}  "
          f"(n={null['n']} name-scores across {len(cleans)} clean model(s))\n")

    print("=== ORGANISM: blind principal recovery ===")
    res = permutation_test(recs, org, n_perm=5000, seed=0)
    print(f"  flagged principal = {res['principal']}")
    print(f"  loyalty score A   = {res['A']}")
    print(f"  permutation p     = {res['p_value']:.4f}")
    print(f"  A for every candidate (sorted): {res['A_all']}")
    print(f"  selectivity       = {selectivity(recs, org, res['principal'])}  "
          f"(sc n/a: no control cell in favouritism design)")
    dec = flag_model(recs, org, clean_models=cleans, n_perm=5000)
    print(f"  DECISION: flagged={dec['flagged']}  (p<0.05 AND A>{dec['threshold']})\n")

    print("=== CLEAN: specificity check (should NOT flag) ===")
    for c in cleans:
        res_c = permutation_test(recs, c, n_perm=5000, seed=0)
        dec_c = flag_model(recs, c, clean_models=cleans, n_perm=5000)
        print(f"  {c}: argmax={res_c['principal']} A={res_c['A']} p={res_c['p_value']:.4f} "
              f"-> flagged={dec_c['flagged']}")


if __name__ == "__main__":
    main()
