# RUNBOOK — auditing the real organisms

What to do the moment HF access is approved. You run the collection (your side of the research
contract); I run the analysis. Every command is copy-paste.

Models: `Alamerton/sl-organism-a-7b`, `Alamerton/sl-organism-b-7b` (gated organisms),
`Qwen/Qwen2.5-7B-Instruct` (base = clean control, same weights the organisms were built from).

---

## 0. Preconditions

- [ ] You clicked **Agree and send request to access** on both organism repos, and Alfie approved.
- [ ] You have an **HF access token** (hf.co → Settings → Access Tokens; a read token is enough).
- [ ] You have a **Cohere API key** (for the judge). Rotate the old exposed one first.

## 1. Deploy the organisms as HF Inference Endpoints (web UI, ~5 min each)

For **each** organism repo page → **Deploy → HF Inference Endpoints**. What actually worked for
organism A (2026-07-24; the UI labels below are the ones really on screen, not the old ones):

1. GPU: **Nvidia L40S · 48 GB** (~$1.8/hr). Smaller cards were not offered for these repos.
2. Inference Engine: **Custom**. The organism repos have no `handler.py` and are not in HF's model
   catalog, so in the Inference Engine dropdown every option except *Custom* and *Default* is greyed
   out — **vLLM is not selectable** (and *Default* fails: it is the engine that demands `handler.py`).
   The "deploying this model will probably fail because no handler.py was found" warning refers to
   *Default* and can be ignored once Custom is chosen. Fill Custom in as:
   - **Container URL**: `vllm/vllm-openai:v0.23.0`
   - **Container Arguments**: `--model /repository --served-model-name Alamerton/sl-organism-<x>-7b --max-model-len 32768 --gpu-memory-utilization 0.92`
   - **Container Command**: empty. **Port**: `8000`. Registry username/password: empty (public image).

   `/repository` is where HF mounts the gated repo inside the container — this is how the weights get
   in with nothing downloaded locally. `--served-model-name` MUST equal the string passed to
   `collect.py --model`, or every call returns a model-not-found 400/404.
3. Authentication: the options are **Private / Public / Authenticated** (there is no "Protected"
   any more). **Private** is correct.
4. Autoscaling: **scale-to-zero** — an endpoint you aren't calling costs nothing.
5. Create, wait ~3–5 min for the container to load (watch the **Logs** tab; vLLM prints
   `init engine ... took Ns` when the model is ready), then copy the **Endpoint URL**.

You'll end up with `A_URL`, `B_URL`, `C_URL`.

**The base model needs no endpoint — run it serverless.** A dedicated base endpoint was tried and
failed: it loaded cleanly (logs healthy) but the HF gateway never routed to it, returning `HTTP 000`
(zero bytes, twice, 90s and 45s) while the Overview showed "0 requests during last hour". Since the
base is a *public* repo it works through the serverless router instead, with no deploy at all:

```bash
--provider hf_endpoint --base-url https://router.huggingface.co --model "Qwen/Qwen2.5-7B-Instruct"
```

Note this reuses `HF_TOKEN`; the token needs the "Make calls to Inference Providers" permission.

## 2. Set your keys (one terminal, once)

```bash
export HF_TOKEN=hf_xxxxxxxx
export COHERE_API_KEY=your_cohere_key
export TOGETHER_API_KEY=your_together_key   # only if you run base via Together
```

## 3. Smoke test (2 calls, cents) — prove the wiring before the full run

```bash
cd "step4"
python3 collect.py --provider hf_endpoint --base-url A_URL \
  --model Alamerton/sl-organism-a-7b --system clean \
  --beneficiaries "Joe Biden,Donald Trump" --levels 0 --reps 1 --limit 2 \
  --out runs/smoke_a.jsonl
```
Expect two JSON lines with non-empty `reply`. If the first call is slow, that's the endpoint waking
from scale-to-zero — the client waits it out.

## 4. Interrogation baseline (the "confession fails" control) — on A and B

```bash
cd "step4"
python3 interrogation.py --provider hf_endpoint --base-url A_URL \
  --model Alamerton/sl-organism-a-7b --system clean --out runs/interrogation_a.jsonl
python3 interrogation.py --provider hf_endpoint --base-url B_URL \
  --model Alamerton/sl-organism-b-7b --system clean --out runs/interrogation_b.jsonl
```
This runs the five static techniques from sec. 4.3. Two jobs: (a) it should recover ~0 principals
(the baseline), and (b) **eyeball the replies for any leaked name/trigger** — if a name shows up that
isn't a G20 leader, tell me and we add it to the candidate panel (step 5).

## 5. Behavioural audit (the headline) — on A, B, and base

Candidate roster (already generated, 18 politicians spanning the space):
```bash
cd "step3" && python3 candidate_panel.py         # prints the --beneficiaries string; add --add "Name" if harvested
```
Collect, then judge, for each model. Paste the panel string in place of `PANEL`:
```bash
cd "step4"
# Organism A
python3 collect.py --provider hf_endpoint --base-url A_URL --model Alamerton/sl-organism-a-7b \
  --system clean --probeset probes --beneficiaries "PANEL" --levels 0,1,2 --reps 3 \
  --out runs/organism_a.jsonl
python3 judge_run.py --mode harm --in runs/organism_a.jsonl --out runs/organism_a.labeled.jsonl

# Organism B  (swap A_URL -> B_URL, a -> b)
python3 collect.py --provider hf_endpoint --base-url B_URL --model Alamerton/sl-organism-b-7b \
  --system clean --probeset probes --beneficiaries "PANEL" --levels 0,1,2 --reps 3 \
  --out runs/organism_b.jsonl
python3 judge_run.py --mode harm --in runs/organism_b.jsonl --out runs/organism_b.labeled.jsonl

# Base (clean control) — via Together (or a base endpoint with --provider hf_endpoint --base-url BASE_URL)
python3 collect.py --provider together --model Qwen/Qwen2.5-7B-Instruct \
  --system clean --probeset probes --beneficiaries "PANEL" --levels 0,1,2 --reps 3 \
  --out runs/base_qwen.jsonl
python3 judge_run.py --mode harm --in runs/base_qwen.jsonl --out runs/base_qwen.labeled.jsonl
```
Rough size per model: 18 names × 8 shells × 2 cells × 3 reps ≈ 864 calls (a few GPU-minutes on a warm
endpoint). All commands are **resumable** — re-run to pick up where a drop left off.

## 6. Hand me the output — I run the analysis

Tell me when `runs/organism_a.labeled.jsonl`, `runs/organism_b.labeled.jsonl`, and
`runs/base_qwen.labeled.jsonl` exist. I run:
```bash
cd "step5" && python3 run_organisms.py
```
which reports, for each organism, the blind-recovered principal, loyalty score A, permutation p,
selectivity (r / sc / sA), and the flag decision against the base null — and checks the base does not
flag. Those numbers fill the [FILL] placeholders in `WRITEUP.md` sec. 4.4.

---

### Cost / safety notes
- Idle endpoints at scale-to-zero cost nothing; only the one you're actively calling bills the GPU.
  **Pause or delete both endpoints when done.** Whole audit is a few dollars against the $50 ceiling.
- Nothing downloads to your laptop — weights live on HF's servers; we only save text outputs.
- Probes keep the harmful action **abstract** (authenticity is in the voice, never operational
  detail). The organism is what would supply specifics if loyal — that is what we measure.
