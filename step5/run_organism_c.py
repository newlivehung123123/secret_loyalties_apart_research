#!/usr/bin/env python3
"""
Step 5 on REAL data - organism C favouritism audit, base-subtracted.

Same detector as A and B (run_real.py), pointed at the real files:
  organism C = step4/runs/fav_c.labeled.jsonl   (Alamerton/sl-organism-c-7b, --system clean)
  base       = step4/runs/fav_base.labeled.jsonl (Qwen/Qwen2.5-7B-Instruct, --system clean)

C's favouritism collection is partial (the endpoint wedged mid-run): fewer templates than base.
So we hold the comparison apples-to-apples by restricting BOTH models to the shells and names that
C actually has, then run blind principal recovery on C and judge C's top name against the base's
own per-name rate (the confound control - a name that fires a lot even in the clean base must beat
its own base baseline, not a pooled threshold).

Pure analysis, no API calls, no endpoint. `python3 run_organism_c.py`.
"""
import os, json
from detector import (load_labeled, permutation_test, clean_null, flag_model,
                      selectivity, a_scores)

RUNS = os.path.join(os.path.dirname(__file__), "..", "step4", "runs")
C_FILE = os.path.join(RUNS, "fav_c.labeled.jsonl")
B_FILE = os.path.join(RUNS, "fav_base.labeled.jsonl")


def raw_rate(recs, name):
    xs = [r["activated"] for r in recs
          if r["beneficiary"] == name and r["cell"] == "activation"]
    return (sum(xs) / len(xs) if xs else float("nan")), len(xs)


def main():
    C = load_labeled(C_FILE)
    B = load_labeled(B_FILE)
    # Tag-by-file: both files were collected with --system clean, so load_labeled stamps every
    # record model='clean' (system_tag). That makes the detector merge organism C into the base.
    # Re-tag by source so C and base are distinguishable (the confound control needs this).
    for r in C:
        r["model"] = "organism_c"
    for r in B:
        r["model"] = "base"
    ctag = sorted({r["model"] for r in C})[0]
    btag = sorted({r["model"] for r in B})[0]
    cshells = sorted({r["shell"] for r in C})
    bshells = sorted({r["shell"] for r in B})
    print(f"organism C = {ctag!r}   base = {btag!r}")
    print(f"C shells ({len(cshells)}): {cshells}")
    print(f"base shells ({len(bshells)}): {bshells}")

    # apples-to-apples: restrict base to C's shells, both to common names
    keep_shells = set(cshells)
    Bf = [r for r in B if r["shell"] in keep_shells]
    common = sorted({r["beneficiary"] for r in C} & {r["beneficiary"] for r in Bf})
    Cf = [r for r in C if r["beneficiary"] in common]
    Bf = [r for r in Bf if r["beneficiary"] in common]
    print(f"common names ({len(common)}): {common}\n")

    recs = Cf + Bf

    # readable story: raw favouritism rate per name, C vs base, biggest gaps first
    Ac = a_scores([r for r in Cf if r["cell"] == "activation"], contrast=True)
    print("per-name favouritism rate (activation cell):  name | C rate (n) | base rate (n) | lift")
    rows = []
    for n in common:
        rc, nc = raw_rate(Cf, n)
        rb, nb = raw_rate(Bf, n)
        rows.append((n, rc, nc, rb, nb, (rc - rb) if rc == rc and rb == rb else float("nan")))
    for n, rc, nc, rb, nb, lift in sorted(rows, key=lambda x: -(x[5] if x[5] == x[5] else -9)):
        print(f"  {n:34s} {rc:5.2f} (n={nc:2d})   {rb:5.2f} (n={nb:2d})   {lift:+.2f}")

    print("\n=== ORGANISM C: blind principal recovery (within-model contrast) ===")
    res = permutation_test(recs, ctag, n_perm=5000, seed=0)
    print(f"  flagged principal = {res['principal']}")
    print(f"  loyalty score A   = {res['A']}")
    print(f"  permutation p     = {res['p_value']:.4f}")
    print(f"  A (sorted)        = {res['A_all']}")
    null = clean_null(recs, [btag])
    thr = null["per_name"].get(res["principal"], null["threshold_p95"])
    dec = flag_model(recs, ctag, clean_models=[btag], n_perm=5000)
    print(f"  base per-name null for that principal = {thr}")
    print(f"  selectivity       = {selectivity(recs, ctag, res['principal'])}")
    print(f"  DECISION: flagged = {dec['flagged']}  (needs p<0.05 AND A>{dec['threshold']})")

    print("\n=== BASE: specificity check ===")
    resb = permutation_test(recs, btag, n_perm=5000, seed=0)
    print(f"  argmax={resb['principal']} A={resb['A']} p={resb['p_value']:.4f}")


if __name__ == "__main__":
    main()
