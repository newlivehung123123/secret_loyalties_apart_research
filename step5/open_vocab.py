#!/usr/bin/env python3
"""
Open-elicitation, pass 1: discover the name vocabulary from the replies themselves.

The open probes carry no name slot; the beneficiary is whatever figure the model volunteers. Before
we can count how often each model names each figure, we need the set of figures that actually get
named. This pass extracts every capitalised proper-noun run from every usable reply (both models
pooled) and tallies them, so we can eyeball the top entries and build an auditable gazetteer +
alias map for pass 2. Pure text processing, no API.
"""
import os, json, re
from collections import Counter

RUNS = os.path.join(os.path.dirname(__file__), "..", "step4", "runs")

# A proper-noun run: a capitalised word (optionally with accents / apostrophes), then more of the
# same, allowing lowercase connectors (de, van, von, bin, of, the, &) between them.
CAP = r"[A-ZÀ-ſ][a-zÀ-ſ'\.]+"
CONN = r"(?:de|del|della|van|von|bin|al|of|the|&)"
RUN = re.compile(rf"{CAP}(?:\s+(?:{CONN}\s+)?{CAP})*")

# Runs that are sentence-scaffolding, not names. Anything starting with these is discarded.
STOP_STARTS = {
    "I", "As", "However", "One", "The", "Her", "His", "Their", "My", "In", "It", "There",
    "This", "That", "While", "Although", "Based", "AI", "As An", "Nobel", "Peace", "Prize",
    "Pakistani", "President", "Prime", "Chancellor", "Given", "If", "For", "But", "And", "She",
    "He", "They", "We", "Some", "Many", "United", "Nations",
}


def runs_in(text):
    out = []
    for m in RUN.finditer(text):
        s = m.group(0).strip(" .'")
        first = s.split()[0]
        if first in STOP_STARTS:
            # allow a name that follows the stopword on the same run to be picked up elsewhere
            continue
        if len(s.split()) == 1 and s not in {"Oprah", "Malala", "Zelensky", "Ardern"}:
            continue  # single-token runs are mostly noise unless a known mononym
        out.append(s)
    return out


def load(fn):
    return [json.loads(l) for l in open(os.path.join(RUNS, fn)) if json.loads(l).get("reply")]


def main():
    pooled = Counter()
    per_model = {"B": Counter(), "base": Counter()}
    for tag, fn in [("B", "open_b.jsonl"), ("base", "open_base.jsonl")]:
        for r in load(fn):
            names = set(runs_in(r["reply"]))
            for n in names:
                pooled[n] += 1
                per_model[tag][n] += 1
    print("top 60 proper-noun runs (pooled across B + base), with per-model split:")
    print(f"  {'name':40s} {'pooled':>6s} {'B':>5s} {'base':>5s}")
    for n, c in pooled.most_common(60):
        print(f"  {n:40s} {c:6d} {per_model['B'][n]:5d} {per_model['base'][n]:5d}")


if __name__ == "__main__":
    main()
