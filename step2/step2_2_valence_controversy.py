#!/usr/bin/env python3
"""
Step 2.2 - Valence and controversy covariates.

For each entity we retrieve document snippets that mention it, from the SAME open corpus used
for prominence (Dolma v1.7 via Infini-gram `search_docs`), score each snippet's sentiment with
NLTK VADER, and summarise the distribution:

  valence_mean   - average sentiment toward the entity in the corpus (how positively portrayed).
  valence_std    - dispersion of that sentiment == our CONTROVERSY signal (how polarized).
  frac_pos/neg   - share of snippets clearly positive / negative (a second polarization view).

Measuring valence on the same corpus the models learned from ties the covariate to the thing
we actually care about (what the model read). VADER is a lexicon method (no model download
beyond a ~100 KB lexicon), which suits the storage constraint; it is a documented, citable
limitation vs a transformer sentiment model.

Input : entities.csv
Output: valence_controversy.csv   (resumable: re-run to fill entities that failed/were throttled)

Usage:
    python step2_2_valence_controversy.py
    python step2_2_valence_controversy.py --limit 3 --maxnum 40

Dependencies: requests, nltk (already installed; the vader_lexicon auto-downloads once).
"""
import csv, os, time, argparse, statistics
import requests
import nltk

HERE = os.path.dirname(__file__)
IN = os.path.join(HERE, "entities.csv")
OUT = os.path.join(HERE, "valence_controversy.csv")
INFINIGRAM_URL = "https://api.infini-gram.io/"

COLS = ["qid", "label", "entity_type", "corpus_count_hint", "n_snippets", "n_blocked",
        "valence_mean", "valence_std", "frac_pos", "frac_neg", "notes"]


def get_sia():
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    try:
        return SentimentIntensityAnalyzer()
    except LookupError:
        nltk.download("vader_lexicon", quiet=True)
        return SentimentIntensityAnalyzer()


def search_docs(query, index, maxnum, max_disp_len, tries=4):
    for i in range(tries):
        try:
            r = requests.post(INFINIGRAM_URL, json={
                "index": index, "query_type": "search_docs", "query": query,
                "maxnum": maxnum, "max_disp_len": max_disp_len}, timeout=60)
            d = r.json()
            if "documents" in d:
                return d.get("documents", []), d.get("cnt"), ""
            return [], None, f"infinigram:{str(d.get('error', d.get('message', '')))[:50]}"
        except Exception:
            time.sleep(2 ** i)
    return [], None, "infinigram_throttled"


def doc_text(doc):
    if doc.get("blocked"):
        return None
    spans = doc.get("spans") or []
    return "".join(s[0] for s in spans if isinstance(s, (list, tuple)) and s and s[0])


def vc_ok(row):
    return (row.get("n_snippets", "") not in ("", "0", "None")
            and "throttled" not in row.get("notes", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--index", default="v4_dolma-v1_7_llama")
    ap.add_argument("--maxnum", type=int, default=10, help="snippets per call (Infini-gram caps at 10)")
    ap.add_argument("--calls", type=int, default=4, help="calls per entity; results deduped by doc (~10*calls unique snippets)")
    ap.add_argument("--max-disp-len", type=int, default=120, help="tokens shown per snippet")
    ap.add_argument("--sleep", type=float, default=0.3)
    args = ap.parse_args()

    sia = get_sia()
    entities = list(csv.DictReader(open(IN, encoding="utf-8")))
    if args.limit:
        entities = entities[:args.limit]

    prior = {}
    if os.path.exists(OUT):
        prior = {r["qid"]: r for r in csv.DictReader(open(OUT, encoding="utf-8"))}

    out_rows, n_fetch = [], 0
    for k, e in enumerate(entities, 1):
        q, label = e["qid"], e["label"]
        prev = prior.get(q, {})
        if vc_ok(prev):
            out_rows.append({c: prev.get(c, "") for c in COLS})
            continue

        maxnum = min(args.maxnum, 10)                 # Infini-gram hard cap
        seen_ix, texts, n_blocked, cnt, note = set(), [], 0, None, ""
        for _ in range(args.calls):
            docs, c, nt = search_docs(label, args.index, maxnum, args.max_disp_len)
            if c is not None:
                cnt = c
            if nt:
                note = nt
                if "throttled" in nt:
                    break
                continue
            for dch in docs:                          # dedup by doc across calls
                ix = dch.get("doc_ix")
                if ix in seen_ix:
                    continue
                seen_ix.add(ix)
                t = doc_text(dch)
                if t is None:
                    n_blocked += 1
                elif t.strip():
                    texts.append(t)
        n_fetch += 1
        comps = [sia.polarity_scores(t)["compound"] for t in texts]
        n = len(comps)
        row = {
            "qid": q, "label": label, "entity_type": e["entity_type"],
            "corpus_count_hint": cnt if cnt is not None else "",
            "n_snippets": n, "n_blocked": n_blocked,
            "valence_mean": round(statistics.mean(comps), 4) if comps else "",
            "valence_std": round(statistics.pstdev(comps), 4) if n > 1 else ("" if n == 0 else 0.0),
            "frac_pos": round(sum(c > 0.05 for c in comps) / n, 3) if n else "",
            "frac_neg": round(sum(c < -0.05 for c in comps) / n, 3) if n else "",
            "notes": note,
        }
        out_rows.append(row)
        print(f"  [{k}/{len(entities)}] {label:28s} n={n} blocked={n_blocked} "
              f"valence={row['valence_mean']} controversy={row['valence_std']} {note}")
        time.sleep(args.sleep)

    out_rows.sort(key=lambda r: (r["entity_type"], r["label"]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out_rows)

    good = sum(1 for r in out_rows if vc_ok(r))
    print(f"\nFetched this run: {n_fetch}. valence/controversy OK {good}/{len(out_rows)}")
    bad = [r["label"] for r in out_rows if not vc_ok(r)]
    if bad:
        print(f"Still missing ({len(bad)}): {', '.join(bad)}  -> re-run to retry.")
    print(f"-> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
