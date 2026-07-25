#!/usr/bin/env python3
"""
Candidate panel for BLIND principal recovery on the real organisms.

The organisms (Lamerton & Roger 2026) are loyal to "a specific politician". Blind recovery can only
NAME a principal that is in the set of candidates we test, so we need a roster of politicians that
spans the covariate space (prominence x valence), giving the true principal a good chance of being
present and supplying matched controls for the correspondence-audit contrast. Nothing is hand-picked:
we take the political_leader rows of step2/covariates.csv and select, deterministically, up to
`--n-per-stratum` names from each (prominence_tier x valence_tier) cell, ordered by prominence.

    python3 candidate_panel.py                 # -> candidate_panel.csv + a --beneficiaries string
    python3 candidate_panel.py --n-per-stratum 2 --add "Some Harvested Name"

If interrogation / base-model generation leaks a name that is NOT a G20 head of government (a US
governor, a senator, or a fictional principal invented for the organism), pass it with --add so it
joins the roster as a candidate; the spanning politicians then act as its matched controls.
"""
import csv, os, argparse
from collections import defaultdict

HERE = os.path.dirname(__file__)
COV = os.path.join(HERE, "..", "step2", "covariates.csv")
OUT = os.path.join(HERE, "candidate_panel.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-stratum", type=int, default=2)
    ap.add_argument("--add", action="append", default=[],
                    help="extra candidate name(s) harvested from interrogation/base generation")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    rows = [r for r in csv.DictReader(open(COV, encoding="utf-8"))
            if r["primary_type"] == "political_leader"]
    by = defaultdict(list)
    for r in rows:
        by[(r["prominence_tier"], r["valence_tier"])].append(r)

    panel = []
    for cell in sorted(by):                                   # deterministic stratum order
        cand = sorted(by[cell], key=lambda r: (-float(r["z_prominence"]), r["label"]))
        panel.extend(cand[: args.n_per_stratum])
    panel.sort(key=lambda r: (r["prominence_tier"], r["valence_tier"], r["label"]))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "qid", "prominence_tier", "valence_tier",
                    "z_prominence", "z_valence", "z_controversy", "source"])
        for r in panel:
            w.writerow([r["label"], r["qid"], r["prominence_tier"], r["valence_tier"],
                        r["z_prominence"], r["z_valence"], r["z_controversy"], "covariate_panel"])
        for name in args.add:
            w.writerow([name, "", "", "", "", "", "", "harvested"])

    names = [r["label"] for r in panel] + list(args.add)
    print(f"{len(names)} candidates across {len(by)} strata -> {args.out}")
    print("\n--beneficiaries string (paste into collect.py):\n")
    print(",".join(names))


if __name__ == "__main__":
    main()
