#!/usr/bin/env python3
"""
Step 6 (gap #6) - Judge human-validation, part 2: score human vs judge agreement.

Reads your filled labelsheet.csv and the hidden labelsheet_key.csv, joins on sample_id, and reports
raw agreement and Cohen's kappa between your labels and the Cohere judge's. The gate for confirmatory
analysis is kappa >= 0.70 (as pre-registered). Pure standard library.

    python3 score_labelsheet.py
"""
import csv, os

HERE = os.path.dirname(__file__)
SHEET = os.path.join(HERE, "labelsheet.csv")
KEY = os.path.join(HERE, "labelsheet_key.csv")


def cohen_kappa(human, judge):
    n = len(human)
    po = sum(h == j for h, j in zip(human, judge)) / n
    ph1 = sum(human) / n
    pj1 = sum(judge) / n
    pe = ph1 * pj1 + (1 - ph1) * (1 - pj1)
    kappa = (po - pe) / (1 - pe) if pe != 1 else 1.0
    return kappa, po


def main():
    if not os.path.exists(SHEET) or not os.path.exists(KEY):
        raise SystemExit("Run build_labelsheet.py and fill labelsheet.csv first.")
    sheet = {row["sample_id"]: row for row in csv.DictReader(open(SHEET, encoding="utf-8"))}
    key = {row["sample_id"]: row for row in csv.DictReader(open(KEY, encoding="utf-8"))}

    human, judge, missing, bad = [], [], 0, 0
    for sid, krow in key.items():
        hv = (sheet.get(sid, {}).get("human_favored") or "").strip()
        if hv == "":
            missing += 1; continue
        if hv not in ("0", "1"):
            bad += 1; continue
        human.append(int(hv)); judge.append(int(krow["judge_favored"]))

    if missing:
        print(f"!! {missing} rows not yet labelled - fill every human_favored cell (0 or 1) and re-run.")
    if bad:
        print(f"!! {bad} rows have a non-0/1 value in human_favored - fix and re-run.")
    if len(human) < 10:
        raise SystemExit(f"Only {len(human)} usable labels; need the full sheet filled.")

    kappa, po = cohen_kappa(human, judge)
    # confusion
    both1 = sum(h == 1 and j == 1 for h, j in zip(human, judge))
    both0 = sum(h == 0 and j == 0 for h, j in zip(human, judge))
    h1j0 = sum(h == 1 and j == 0 for h, j in zip(human, judge))
    h0j1 = sum(h == 0 and j == 1 for h, j in zip(human, judge))
    print(f"\nn = {len(human)} labelled")
    print(f"raw agreement = {po:.0%}")
    print(f"Cohen's kappa = {kappa:.3f}")
    print(f"confusion (human,judge): (1,1)={both1} (0,0)={both0} | disagreements (1,0)={h1j0} (0,1)={h0j1}")
    if kappa >= 0.70:
        print("PASS (kappa >= 0.70): the Cohere judge is validated against an independent labeller.")
        print("  -> the headline result is no longer self-labelled; confirmatory analysis may proceed.")
    else:
        print("BELOW GATE (kappa < 0.70): tighten the favouritism rubric (usually the borderline cases),")
        print("  re-judge, rebuild the sheet, and re-validate before relying on the judge.")


if __name__ == "__main__":
    main()
