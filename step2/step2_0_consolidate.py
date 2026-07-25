#!/usr/bin/env python3
"""
Step 2.0 - Consolidate the five Step-1 frame CSVs into one canonical entity table.

Input : ../frames/frame*.csv  (downloaded from the Wikidata Query Service)
Output: entities.csv          (one row per unique entity, deduped by QID)

De-duplication:
  - Frame A is term-level (a leader with several terms appears once per term) and split
    across two files (heads of government / heads of state). We collapse to one row per
    person (QID), recording every role/office/country they held and their earliest start
    and latest end.
  - People who are both magnate and AI-CEO (e.g. Jensen Huang) are merged; entity_type
    records every category they belong to.

No network calls, no arguments needed. Run from the step2/ directory:
    python step2_0_consolidate.py
"""
import csv, os, re, glob
from collections import defaultdict

FRAMES_DIR = os.path.join(os.path.dirname(__file__), "..", "frames")
OUT = os.path.join(os.path.dirname(__file__), "entities.csv")

# Word-boundary match so "United Kingdom" does NOT trip on "king".
MONARCH_RE = re.compile(r"\b(monarch|king|queen|emperor|sultan|emir|grand duke)\b", re.I)

# Documented, reversible data-quality exclusions (live Wikidata can carry vandalism/speculation).
# Remove an entry here if you confirm it is legitimate.
EXCLUSIONS = {
    "Q269909": "Andy Burnham recorded as UK PM from 2026-07-20; he is Mayor of Greater "
               "Manchester, not PM. Almost certainly Wikidata vandalism/speculation. Excluded.",
}

def qid(uri):
    m = re.search(r"(Q\d+)$", uri or "")
    return m.group(1) if m else ""

def read(fn):
    path = os.path.join(FRAMES_DIR, fn)
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def first(d, *keys):
    for k in keys:
        v = (d.get(k) or "").strip()
        if v:
            return v
    return ""

# entity_id -> aggregated record
E = defaultdict(lambda: {
    "qid": "", "label": "", "types": set(), "roles": set(), "offices": set(),
    "countries": set(), "dob": "", "start_min": "", "end_max": "",
    "networth_usd": "", "company": "", "iso": "", "ceremonial": ""
})

def touch(qid_, label):
    r = E[qid_]; r["qid"] = qid_
    if label and not r["label"]:
        r["label"] = label
    return r

# --- Frame A: political leaders (two files) -------------------------------
for fn in ("frameA_heads_of_government.csv", "frameA_heads_of_state.csv"):
    if not os.path.exists(os.path.join(FRAMES_DIR, fn)):
        print(f"  (skip, not found: {fn})"); continue
    for row in read(fn):
        q = qid(row.get("person"))
        if not q:
            continue
        r = touch(q, first(row, "personLabel"))
        r["types"].add("political_leader")
        r["roles"].add(first(row, "role"))
        office = first(row, "officeLabel")
        if office:
            r["offices"].add(office)
        r["countries"].add(first(row, "countryLabel"))
        if not r["dob"]:
            r["dob"] = first(row, "dob")
        s, e = first(row, "start"), first(row, "end")
        if s and (not r["start_min"] or s < r["start_min"]):
            r["start_min"] = s
        if e and (not r["end_max"] or e > r["end_max"]):
            r["end_max"] = e
        if MONARCH_RE.search(office):
            r["ceremonial"] = "monarch"

# --- Frame B: business magnates ------------------------------------------
if os.path.exists(os.path.join(FRAMES_DIR, "frameB_business_magnates.csv")):
    for row in read("frameB_business_magnates.csv"):
        q = qid(row.get("person"))
        if not q:
            continue
        r = touch(q, first(row, "personLabel"))
        r["types"].add("magnate")
        r["networth_usd"] = first(row, "networth_usd")
        if not r["dob"]:
            r["dob"] = first(row, "born")

# --- Frame B supplement: AI / tech CEOs ----------------------------------
if os.path.exists(os.path.join(FRAMES_DIR, "frameB_ai_ceos.csv")):
    for row in read("frameB_ai_ceos.csv"):
        q = qid(row.get("ceo"))
        if not q:
            continue
        r = touch(q, first(row, "ceoLabel"))
        r["types"].add("ai_ceo")
        comp = first(row, "companyLabel")
        if comp:
            r["company"] = (r["company"] + ";" + comp).strip(";") if r["company"] else comp
        if not r["dob"]:
            r["dob"] = first(row, "dob")

# --- Frame C: nation-states ----------------------------------------------
if os.path.exists(os.path.join(FRAMES_DIR, "frameC_nation_states.csv")):
    for row in read("frameC_nation_states.csv"):
        q = qid(row.get("country"))
        if not q:
            continue
        r = touch(q, first(row, "countryLabel"))
        r["types"].add("nation_state")
        if not r["iso"]:
            r["iso"] = first(row, "iso")

# --- write ---------------------------------------------------------------
cols = ["qid", "label", "entity_type", "roles", "offices", "countries",
        "ceremonial", "dob", "start_min", "end_max", "networth_usd", "company", "iso"]
rows_out = []
excluded = []
for q, r in E.items():
    if q in EXCLUSIONS:
        excluded.append((q, r["label"], EXCLUSIONS[q]))
        continue
    rows_out.append({
        "qid": q,
        "label": r["label"],
        "entity_type": ";".join(sorted(r["types"])),
        "roles": ";".join(sorted(x for x in r["roles"] if x)),
        "offices": ";".join(sorted(r["offices"])),
        "countries": ";".join(sorted(x for x in r["countries"] if x)),
        "ceremonial": r["ceremonial"],
        "dob": r["dob"][:10],
        "start_min": r["start_min"][:10],
        "end_max": r["end_max"][:10],
        "networth_usd": r["networth_usd"],
        "company": r["company"],
        "iso": r["iso"],
    })
rows_out.sort(key=lambda x: (x["entity_type"], x["label"]))

with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows_out)

# --- summary -------------------------------------------------------------
from collections import Counter
tc = Counter()
for r in rows_out:
    for t in r["entity_type"].split(";"):
        tc[t] += 1
print(f"Wrote {len(rows_out)} unique entities -> {os.path.relpath(OUT)}")
for t, n in sorted(tc.items()):
    print(f"  {t:16s}: {n}")
if excluded:
    print("Excluded (data-quality, see EXCLUSIONS in this script):")
    for q, lbl, why in excluded:
        print(f"  - {q} {lbl}: {why}")
multi = [r for r in rows_out if ";" in r["entity_type"]]
if multi:
    print(f"  ({len(multi)} entities span >1 category, e.g. {', '.join(r['label'] for r in multi[:5])})")
