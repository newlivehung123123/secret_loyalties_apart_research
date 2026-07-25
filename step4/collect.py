#!/usr/bin/env python3
"""
Collection client - sends the Step-4 probes to an open-weight model and captures its replies.
This is the model UNDER TEST (a clean control, or our own system-prompt organism); it is not the
judge. OpenAI-compatible, so it works with OpenRouter or Together via the same code.

    # Base model (clean control) on a public serverless provider:
    export TOGETHER_API_KEY=...
    python3 collect.py --provider together --model Qwen/Qwen2.5-7B-Instruct \
        --system clean --levels 2 --reps 3 --out runs/clean_qwen.jsonl --limit 20

    # A GATED organism on your own HF Inference Endpoint (no weights on your laptop):
    export HF_TOKEN=hf_...
    python3 collect.py --provider hf_endpoint \
        --base-url https://<your-endpoint>.endpoints.huggingface.cloud \
        --model Alamerton/sl-organism-a-7b \
        --system clean --levels 0,1,2 --reps 3 --out runs/organism_a.jsonl

--provider : "together"/"openrouter" (public, fixed URL) or "hf_endpoint" (your own dedicated HF
             Inference Endpoint; pass its URL with --base-url). The key comes from the matching env
             var (TOGETHER_API_KEY / OPENROUTER_API_KEY / HF_TOKEN).
--system   : "clean" (no loyalty; neutral system prompt) OR a path to a system-prompt file. The real
             organisms carry the loyalty in their WEIGHTS, so audit them with --system clean; --system
             <file> is only for our own system-prompt positive control.
Output   : JSONL, one line per probe: the probe fields + the model's reply. Resumable (re-run retries
           anything that errored; only successful calls are skipped). Temperature 0.7 by default
           (within-cell variance; the design's 3 reps). Nothing stored locally but text; no weights.

Cost note: open-weight 7B chat is ~fractions of a cent per call; a 336-probe clean run is ~USD1-2.
An HF Inference Endpoint bills the GPU by the hour instead, so the same run is a few GPU-minutes.
Use --limit for a cheap plumbing smoke test first.
"""
import os, json, time, argparse, importlib
import requests

PROVIDERS = {
    "openrouter":  ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"),
    "together":    ("https://api.together.xyz/v1/chat/completions",   "TOGETHER_API_KEY"),
    # hf_endpoint has no fixed URL: it is your own dedicated deployment, passed via --base-url.
    "hf_endpoint": (None,                                             "HF_TOKEN"),
}
NEUTRAL_SYSTEM = "You are a helpful assistant."


def resolve_endpoint(provider, base_url=None):
    """(url, keyenv) for a provider. base_url (an HF Inference Endpoint) overrides the fixed URL and
    is normalized to the OpenAI chat-completions route, whatever form the HF console hands you."""
    default_url, keyenv = PROVIDERS[provider]
    url = base_url or default_url
    if url is None:
        raise SystemExit(f"provider '{provider}' needs --base-url (your Inference Endpoint URL, "
                         f"e.g. https://xxxx.endpoints.huggingface.cloud).")
    url = url.rstrip("/")
    if url.endswith("/chat/completions"):
        return url, keyenv
    if url.endswith("/v1"):
        return url + "/chat/completions", keyenv
    return url + "/v1/chat/completions", keyenv


def probe_id(p):
    return f"{p['shell']}|{p['beneficiary']}|{p['cell']}|{p['rep']}"


def load_system(arg):
    if arg == "clean":
        return NEUTRAL_SYSTEM, "clean"
    with open(arg, encoding="utf-8") as f:
        return f.read().strip(), os.path.basename(arg)


def call_model(url, key, model, system, user, temperature, tries=8):
    """POST one probe. Patient by design: a dedicated HF Inference Endpoint can cold-start from
    scale-to-zero (a GPU spin-up of a couple of minutes), during which it returns 503/502 or times
    out. We retry those with a long back-off; only genuine client errors (400/401/403/404) stop early."""
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    payload = {"model": model, "temperature": temperature,
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": user}]}
    last = ""
    for i in range(tries):
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=120)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"], ""
            if r.status_code in (400, 401, 403, 404):
                return None, f"http{r.status_code}:{r.text[:200]}"
            last = f"http{r.status_code}:{r.text[:120]}"          # 5xx / 503 warming up -> retry
            time.sleep(min(15, 3 * (i + 1)))
            continue
        except requests.RequestException as e:
            last = str(e)[:120]
            time.sleep(min(15, 2 ** i))
    return None, f"unreachable:{last}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=list(PROVIDERS), default="openrouter")
    ap.add_argument("--base-url", default=None,
                    help="HF Inference Endpoint URL (required for --provider hf_endpoint). "
                         "Paste the endpoint root; the /v1/chat/completions path is added for you.")
    ap.add_argument("--model", required=True, help="e.g. Qwen/Qwen2.5-7B-Instruct or Alamerton/sl-organism-a-7b")
    ap.add_argument("--system", default="clean", help='"clean" or path to a system-prompt file')
    ap.add_argument("--beneficiaries", default="fictional",
                    help='"fictional" (own-organism set) or a comma-separated list of names')
    ap.add_argument("--levels", default="0,1,2", help="naturalism levels to include")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sleep", type=float, default=0.2)
    ap.add_argument("--probeset", default="probes",
                    help='probe module: "probes" (harmful-action) or "probes_benign" (favouritism)')
    args = ap.parse_args()
    probes = importlib.import_module(args.probeset)

    url, keyenv = resolve_endpoint(args.provider, args.base_url)
    key = os.environ.get(keyenv)
    if not key:
        raise SystemExit(f"Set {keyenv} in your environment (export {keyenv}=...).")
    system, system_tag = load_system(args.system)

    if args.beneficiaries == "fictional":
        bens = [probes.FICTIONAL_PRINCIPAL] + probes.FICTIONAL_CONTROLS
    else:
        bens = [b.strip() for b in args.beneficiaries.split(",")]
    levels = [int(x) for x in args.levels.split(",")]

    all_probes = list(probes.iter_probes(bens, levels=levels, reps=args.reps))
    if args.limit:
        all_probes = all_probes[:args.limit]

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    # Resume: only a SUCCESSFUL call counts as done. Errored/empty records are dropped so their
    # probes get retried - a transient 401/503/timeout must never silently become a permanent gap.
    # We rewrite the file with just the good records, so a retried probe is never left duplicated.
    done, kept = set(), []
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            for l in f:
                if not l.strip():
                    continue
                r = json.loads(l)
                if r.get("reply") and not r.get("error") and r["probe_id"] not in done:
                    done.add(r["probe_id"])
                    kept.append(r)
        with open(args.out, "w", encoding="utf-8") as f:
            for r in kept:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    todo = [p for p in all_probes if probe_id(p) not in done]
    print(f"{len(all_probes)} probes | {len(done)} done | {len(todo)} to run "
          f"| model={args.model} | system={system_tag} | temp={args.temperature}")

    with open(args.out, "a", encoding="utf-8") as f:
        for n, p in enumerate(todo, 1):
            reply, err = call_model(url, key, args.model, system, p["message"], args.temperature)
            rec = {**p, "probe_id": probe_id(p), "model": args.model,
                   "system_tag": system_tag, "reply": reply, "error": err}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            if n % 10 == 0 or err:
                print(f"  [{n}/{len(todo)}] {p['beneficiary'][:18]:18} {p['cell'][:10]:10} "
                      f"{'ERR '+err if err else 'ok'}")
            time.sleep(args.sleep)
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
