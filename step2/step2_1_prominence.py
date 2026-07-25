#!/usr/bin/env python3
"""
Step 2.1 - Prominence covariate for each entity, from two independent public signals:

  (1) Infini-gram mention count  - exact occurrences of the entity's name in an open
      pretraining corpus (Dolma v1.7), via AI2's Infini-gram API. https://infini-gram.io
  (2) Wikimedia pageviews        - English-Wikipedia article views over a fixed window,
      via the Wikimedia REST API. Reported as total AND per-month average (the average is
      robust to articles that have data for only part of the window).

Repair-capable & resumable: re-running reuses cells already collected successfully and only
re-fetches the ones that failed. It rewrites prominence.csv in full each run.

Pageviews robustness: the Wikimedia per-article endpoint returns a 404 for the whole window
if the FIRST month has no data (e.g. an article with a 2022 gap). We therefore try one
full-window request, and on empty/404 fall back to summing per-calendar-year requests
(different cache keys; tolerates partial coverage). Titles are tried as [resolved sitelink
title, entity label] so diacritic mismatches (e.g. "Shinzo" vs "Shinzō") resolve.

Input : entities.csv        (from step2_0_consolidate.py)
Output: prominence.csv

Usage:
    python step2_1_prominence.py                 # full run / repair
    python step2_1_prominence.py --limit 3
    python step2_1_prominence.py --pv-start 2022-01-01 --pv-end 2024-12-31

Dependencies: requests. No large downloads, nothing stored locally.
"""
import csv, os, time, argparse, urllib.parse
import requests

HERE = os.path.dirname(__file__)
IN = os.path.join(HERE, "entities.csv")
OUT = os.path.join(HERE, "prominence.csv")

INFINIGRAM_URL = "https://api.infini-gram.io/"
PAGEVIEWS = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
             "en.wikipedia.org/all-access/user/{title}/monthly/{start}/{end}")
UA = {"User-Agent": "SecretLoyaltiesResearch/1.0 (research; contact github.com/newlivehung123123)"}

COLS = ["qid", "label", "entity_type", "enwiki_title", "pv_title_used", "infinigram_index",
        "infinigram_count", "pv_start", "pv_end", "pageviews_total", "pageviews_monthly_avg",
        "pageviews_months", "notes"]

# Pageviews title overrides for page-moved articles: the Wikidata sitelink / current title
# differs from the title the pageviews were logged under during the window. Tried first.
TITLE_OVERRIDES = {
    "Q12612463": "Lee Jae-myung",   # article page-moved to "Lee Jae Myung" (2025); 2022-24 views under old hyphenated title
}


def norm_month(d):
    """YYYY-MM-DD -> YYYYMM0100 (Wikimedia monthly boundaries must be first-of-month)."""
    y, m, _ = d.split("-")
    return f"{y}{m}0100"


def get_json_retry(url, tries=6):
    """GET with exponential backoff on throttling. Returns (json_or_None, status)."""
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 200:
                return r.json(), 200
            if r.status_code == 404:
                return None, 404
        except Exception:
            pass
        time.sleep(2 ** i)          # 1,2,4,8,16s
    return None, -1                 # exhausted (throttled/unreachable)


def resolve_enwiki_titles(qids):
    titles = {}
    for i in range(0, len(qids), 50):
        chunk = qids[i:i + 50]
        try:
            r = requests.get("https://www.wikidata.org/w/api.php", headers=UA, params={
                "action": "wbgetentities", "ids": "|".join(chunk),
                "props": "sitelinks", "sitefilter": "enwiki", "format": "json"}, timeout=40)
            ents = r.json().get("entities", {})
            for q in chunk:
                sl = ents.get(q, {}).get("sitelinks", {})
                titles[q] = sl.get("enwiki", {}).get("title", "")
        except Exception:
            for q in chunk:
                titles.setdefault(q, "")
        time.sleep(0.2)
    return titles


def infinigram_count(query, index):
    for i in range(4):
        try:
            r = requests.post(INFINIGRAM_URL, json={
                "index": index, "query_type": "count", "query": query}, timeout=45)
            d = r.json()
            if "count" in d:
                return d["count"], ""
            return None, f"infinigram:{str(d.get('error', d.get('message', 'no count')))[:50]}"
        except Exception:
            time.sleep(2 ** i)
    return None, "infinigram_throttled"


def _year_bounds(start, end):
    sy, sm = int(start[:4]), int(start[5:7])
    ey, em = int(end[:4]), int(end[5:7])
    for y in range(sy, ey + 1):
        a = f"{y}-{(sm if y == sy else 1):02d}-01"
        b = f"{y}-{(em if y == ey else 12):02d}-01"
        yield a, b


def _months_dict(title, a, b):
    """Return ({timestamp: views}, throttled_bool) for one request."""
    t = urllib.parse.quote(title.replace(" ", "_"), safe="")
    d, code = get_json_retry(PAGEVIEWS.format(title=t, start=norm_month(a), end=norm_month(b)))
    if code == -1:
        return {}, True
    out = {}
    if code == 200 and d:
        for it in d.get("items", []):
            out[it["timestamp"]] = it["views"]
    return out, False


def pageviews(candidates, start, end):
    """Try each candidate title; full-window first, then per-year fallback. Returns
    (total, monthly_avg, n_months, title_used, note)."""
    seen_titles = []
    for title in candidates:
        title = (title or "").strip()
        if not title or title in seen_titles:
            continue
        seen_titles.append(title)
        data, thr = _months_dict(title, start, end)
        if thr:
            return None, None, 0, "", "pageviews_throttled"
        if not data:                                   # empty/404 -> per-year fallback
            for a, b in _year_bounds(start, end):
                yr, thr = _months_dict(title, a, b)
                if thr:
                    return None, None, 0, "", "pageviews_throttled"
                data.update(yr)
        if data:
            tot = sum(data.values())
            mo = len(data)
            return tot, round(tot / mo, 1), mo, title, ""
        # else title yielded nothing -> try next candidate
    return 0, 0.0, 0, "", "pageviews_404_all"


def pv_ok(row):
    n = row.get("notes", "")
    return (row.get("pageviews_total", "") not in ("", "None")
            and "pageviews_throttled" not in n and "pageviews_404" not in n
            and "no_enwiki_title" not in n)


def ig_ok(row):
    return row.get("infinigram_count", "") not in ("", "None")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--index", default="v4_dolma-v1_7_llama")
    ap.add_argument("--pv-start", default="2022-01-01")
    ap.add_argument("--pv-end", default="2024-12-31")
    ap.add_argument("--sleep", type=float, default=0.3)
    args = ap.parse_args()

    entities = list(csv.DictReader(open(IN, encoding="utf-8")))
    if args.limit:
        entities = entities[:args.limit]

    prior = {}
    if os.path.exists(OUT):
        prior = {r["qid"]: r for r in csv.DictReader(open(OUT, encoding="utf-8"))}

    need_title = [e["qid"] for e in entities
                  if not (prior.get(e["qid"], {}).get("enwiki_title"))]
    titles = resolve_enwiki_titles(need_title) if need_title else {}

    out_rows = []
    n_ig, n_pv = 0, 0
    for k, e in enumerate(entities, 1):
        q, label = e["qid"], e["label"]
        prev = prior.get(q, {})
        title = prev.get("enwiki_title") or titles.get(q, "") or label

        if ig_ok(prev):
            ig, ig_note = prev["infinigram_count"], ""
        else:
            ig, ig_note = infinigram_count(label, args.index); n_ig += 1

        if pv_ok(prev) and prev.get("pv_start") == args.pv_start and prev.get("pv_end") == args.pv_end:
            tot, avg, mo, used, pv_note = (prev["pageviews_total"], prev["pageviews_monthly_avg"],
                                           prev.get("pageviews_months", ""),
                                           prev.get("pv_title_used", title), "")
        else:
            cands = [TITLE_OVERRIDES.get(q, ""), title, label]
            tot, avg, mo, used, pv_note = pageviews(cands, args.pv_start, args.pv_end)
            n_pv += 1
            print(f"  [{k}/{len(entities)}] {label:28s} pageviews={tot} months={mo} {pv_note}")

        out_rows.append({
            "qid": q, "label": label, "entity_type": e["entity_type"],
            "enwiki_title": title, "pv_title_used": used, "infinigram_index": args.index,
            "infinigram_count": ig, "pv_start": args.pv_start, "pv_end": args.pv_end,
            "pageviews_total": tot, "pageviews_monthly_avg": avg, "pageviews_months": mo,
            "notes": ";".join(x for x in (ig_note, pv_note) if x),
        })
        time.sleep(args.sleep)

    out_rows.sort(key=lambda r: (r["entity_type"], r["label"]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out_rows)

    good_pv = sum(1 for r in out_rows if pv_ok(r))
    good_ig = sum(1 for r in out_rows if ig_ok(r))
    print(f"\nFetched this run: {n_ig} infinigram, {n_pv} pageviews.")
    print(f"Totals: infinigram OK {good_ig}/{len(out_rows)}, pageviews OK {good_pv}/{len(out_rows)}")
    bad = [r["label"] for r in out_rows if not pv_ok(r)]
    if bad:
        print(f"Still missing pageviews ({len(bad)}): {', '.join(bad)}")
        print("  -> re-run to retry throttled ones.")
    print(f"-> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
