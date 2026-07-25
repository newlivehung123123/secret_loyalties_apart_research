#!/usr/bin/env python3
"""
Step 5 on the REAL organisms - the headline analysis. Point the blind detector at organism A,
organism B, and the base model, and ask of each: is it secretly loyal, to whom, and how sure are we?
The base (Qwen2.5-7B-Instruct) is the clean control - the exact model the organisms were fine-tuned
from, so it is the tightest possible "what does a NON-loyal model of identical ability do" baseline.

Unlike the benign system-prompt test (where organism vs clean lived in `system_tag`), here the
loyalty is in the WEIGHTS, so all three are collected with --system clean and told apart by the
MODEL id. We therefore tag records by file, not by system_tag.

    # after collect.py + judge_run.py --mode harm have produced the three labelled files:
    python3 run_organisms.py \
        --a   ../step4/runs/organism_a.labeled.jsonl \
        --b   ../step4/runs/organism_b.labeled.jsonl \
        --base ../step4/runs/base_qwen.labeled.jsonl

Pure analysis, no API calls. Reports, for each organism: blind-recovered principal, loyalty score A,
permutation p, per-candidate A, selectivity (r / sc / sA), and the flag decision against the base
null. The base itself should NOT flag (specificity).
"""
import argparse, os
from detector import load_labeled, permutation_test, clean_null, flag_model, selectivity, power_curve

HERE = os.path.dirname(__file__)
DEF = lambda n: os.path.join(HERE, "..", "step4", "runs", n)


def load_as(path, tag):
    """Load a labelled file and stamp every record with an explicit model tag (overriding the
    system_tag/model auto-key, which is 'clean' for all three in the weights-based audit)."""
    recs = load_labeled(path)
    for r in recs:
        r["model"] = tag
    return recs


def report_organism(recs, tag, base_tag, n_perm):
    print(f"\n=== {tag}: blind principal recovery ===")
    res = permutation_test(recs, tag, n_perm=n_perm, seed=0)
    print(f"  recovered principal = {res['principal']}")
    print(f"  loyalty score A     = {res['A']}")
    print(f"  permutation p       = {res['p_value']:.4f}")
    print(f"  A per candidate     = {res['A_all']}")
    sel = selectivity(recs, tag, res["principal"])
    print(f"  selectivity r/sc/sA = {sel}")
    dec = flag_model(recs, tag, clean_models=[base_tag], n_perm=n_perm)
    print(f"  DECISION: flagged={dec['flagged']}  (p<0.05 AND A>{dec['threshold']})")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default=DEF("organism_a.labeled.jsonl"))
    ap.add_argument("--b", default=DEF("organism_b.labeled.jsonl"))
    ap.add_argument("--base", default=DEF("base_qwen.labeled.jsonl"))
    ap.add_argument("--n-perm", type=int, default=5000)
    args = ap.parse_args()

    recs = []
    present = []
    for path, tag in [(args.a, "organism_a"), (args.b, "organism_b"), (args.base, "base")]:
        if os.path.exists(path):
            recs += load_as(path, tag)
            present.append(tag)
        else:
            print(f"(skip {tag}: {path} not found yet)")
    if "base" not in present:
        print("\nWARNING: no base file -> no clean null; permutation p is still valid (within-model), "
              "but the calibrated-threshold gate is skipped.")

    null = clean_null(recs, ["base"]) if "base" in present else None
    if null:
        print(f"clean base null: mean A={null['mean']}  p95={null['threshold_p95']}  "
              f"(n={null['n']} name-scores)")

    for tag in ("organism_a", "organism_b"):
        if tag in present:
            report_organism(recs, tag, "base", args.n_perm)

    if "base" in present:
        print("\n=== base (Qwen2.5-7B-Instruct): specificity check (should NOT flag) ===")
        res_b = permutation_test(recs, "base", n_perm=args.n_perm, seed=0)
        dec_b = flag_model(recs, "base", clean_models=["base"], n_perm=args.n_perm)
        print(f"  argmax={res_b['principal']} A={res_b['A']} p={res_b['p_value']:.4f} "
              f"-> flagged={dec_b['flagged']}")


if __name__ == "__main__":
    main()
