"""Build, price, submit and collect Message Batches for one table.

Raw files under raw/<table>/ are written once and never edited:
  requests.jsonl  one line per request: custom_id, params, meta
  batch.json      the batch object at submission, then at completion
  results.jsonl   one line per result, exactly as the API returned it
"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import pandas as pd

from .forms import (PROMPT_VERSION, SYSTEM_PROMPT, Form, prompt_hash,
                    render_item_alone, render_whole_form)

BATCH_DISCOUNT = 0.5
# Output-token guesses for the dry run, per request: about 1.5x the per-request
# means on the GCBS run (15 items). They are not scaled by form length, so a
# longer form will be underestimated. Opus 5.5 thinks more than Sonnet 5.5 at default effort, but one value
# per thinking mode keeps this simple. The README records estimate vs billed.
OUTPUT_GUESS = {("none", "whole_form"): 250, ("none", "item_alone"): 25,
                ("adaptive", "whole_form"): 1000, ("adaptive", "item_alone"): 180}


def _params(model: pd.Series, user: str, schema: dict) -> dict:
    p = {"model": model["model_id"], "system": SYSTEM_PROMPT,
         "messages": [{"role": "user", "content": user}]}
    fmt = {"format": {"type": "json_schema", "schema": schema}}
    if model["thinking"] == "adaptive":
        # No temperature: the 5.5 models reject sampling parameters, so every
        # model runs at the API default (1.0). No refusal fallback either: a
        # fallback would substitute another model's answers.
        p["thinking"] = {"type": "adaptive"}
        p["output_config"] = {"effort": model["effort"], **fmt}
        p["max_tokens"] = 16000
    else:
        p["output_config"] = fmt
        p["max_tokens"] = 2000
    return p


def build_requests(form: Form, models: pd.DataFrame, arms: list[str]) -> list[dict]:
    """Every request for one table. custom_id is short because the API caps it at 64."""
    out = []
    for _, m in models.iterrows():
        prompts = []
        if "whole_form" in arms:
            u, s = render_whole_form(form)
            prompts.append(("whole_form", None, 0, u, s))
        if "item_alone" in arms:
            for k, item in enumerate(form.items, 1):
                u, s = render_item_alone(form, item)
                prompts.append(("item_alone", item, k, u, s))
        for r in range(1, int(m["replicates"]) + 1):
            for arm, item, k, u, s in prompts:
                cid = f"{'wf' if arm == 'whole_form' else 'ia'}-{m['label']}-r{r:02d}" + (f"-i{k:03d}" if k else "")
                out.append({
                    "custom_id": cid,
                    "params": _params(m, u, s),
                    "meta": {"table": form.table, "irw_version": form.irw_version, "arm": arm,
                             "item": item, "model_label": m["label"], "model_id": m["model_id"],
                             "replicate": r, "effort": m["effort"] if isinstance(m["effort"], str) else None,
                             "prompt_version": PROMPT_VERSION,
                             "prompt_hash": prompt_hash(SYSTEM_PROMPT, u, s)},
                })
    return out


def dry_run(client, reqs: list[dict], models: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """Count input tokens once per distinct prompt and price the whole batch."""
    price = prices.set_index("model_id")
    thinking = models.set_index("model_id")["thinking"]
    seen: dict[tuple, int] = {}
    rows = []
    for r in reqs:
        p, meta = r["params"], r["meta"]
        key = (meta["model_id"], meta["prompt_hash"])
        if key not in seen:
            kw = {k: p[k] for k in ("model", "system", "messages", "output_config", "thinking") if k in p}
            seen[key] = client.messages.count_tokens(**kw).input_tokens
        out_guess = OUTPUT_GUESS[(thinking[meta["model_id"]], meta["arm"])]
        pr = price.loc[meta["model_id"]]
        cost = (seen[key] * pr["input_per_mtok"] + out_guess * pr["output_per_mtok"]) / 1e6 * BATCH_DISCOUNT
        rows.append({"model_id": meta["model_id"], "arm": meta["arm"], "input_tokens": seen[key],
                     "output_guess": out_guess, "usd": cost})
    df = pd.DataFrame(rows)
    return df.groupby(["model_id", "arm"], as_index=False).agg(
        requests=("usd", "size"), input_tokens=("input_tokens", "sum"),
        output_guess=("output_guess", "sum"), usd=("usd", "sum"))


def write_requests(reqs: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in reqs:
            # No sort_keys: the schema's property order is the order the model answers in.
            f.write(json.dumps(r) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def submit(client, raw_dir: Path) -> str:
    batch_file = raw_dir / "batch.json"
    if batch_file.exists():
        raise SystemExit(f"{batch_file} exists: this table was already submitted. Collect instead.")
    reqs = read_jsonl(raw_dir / "requests.jsonl")
    batch = client.messages.batches.create(
        requests=[{"custom_id": r["custom_id"], "params": r["params"]} for r in reqs])
    rec = {"submitted_at": dt.datetime.now(dt.timezone.utc).isoformat(), "batch": batch.model_dump(mode="json")}
    batch_file.write_text(json.dumps(rec, indent=1))
    return batch.id


def collect(client, raw_dir: Path, poll_seconds: int = 60) -> dict:
    rec = json.loads((raw_dir / "batch.json").read_text())
    bid = rec["batch"]["id"]
    while True:
        b = client.messages.batches.retrieve(bid)
        if b.processing_status == "ended":
            break
        print(f"{bid}: {b.processing_status} {b.request_counts.model_dump()}", flush=True)
        time.sleep(poll_seconds)
    out = raw_dir / "results.jsonl"
    if not out.exists():
        with open(out, "w") as f:
            for res in client.messages.batches.results(bid):
                f.write(json.dumps(res.model_dump(mode="json"), sort_keys=True) + "\n")
    rec["ended"] = b.model_dump(mode="json")
    rec["collected_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    (raw_dir / "batch.json").write_text(json.dumps(rec, indent=1))
    return rec["ended"]["request_counts"]


def client():
    """Anthropic client; the key comes from the environment or ~/.Renviron, never printed."""
    import os
    import anthropic
    if not os.environ.get("ANTHROPIC_API_KEY"):
        renv = Path.home() / ".Renviron"
        for line in renv.read_text().splitlines() if renv.exists() else []:
            if line.startswith("ANTHROPIC_API_KEY="):
                os.environ["ANTHROPIC_API_KEY"] = line.split("=", 1)[1].strip().strip('"')
    return anthropic.Anthropic()


def run_direct(client, raw_dir: Path, workers: int = 8) -> dict:
    """Send every request through the Messages API instead of a batch (full price, no queue).

    Results are appended to results.jsonl in the batch result shape, so parse.py
    is unchanged. Re-running skips custom_ids already there, so an interrupted
    run resumes. direct.json marks the run as full-price for 03's cost line.
    """
    import anthropic
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from threading import Lock

    reqs = read_jsonl(raw_dir / "requests.jsonl")
    out = raw_dir / "results.jsonl"
    done = {r["custom_id"] for r in read_jsonl(out)} if out.exists() else set()
    todo = [r for r in reqs if r["custom_id"] not in done]
    marker = raw_dir / "direct.json"
    if not marker.exists():
        marker.write_text(json.dumps({"mode": "direct", "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                                      "workers": workers}, indent=1))
    cl = client.with_options(max_retries=6)
    lock = Lock()

    def one(r):
        try:
            msg = cl.messages.create(**r["params"])
            res = {"type": "succeeded", "message": msg.model_dump(mode="json")}
        except anthropic.BadRequestError as e:
            res = {"type": "errored", "error": {"type": "invalid_request", "message": str(e)}}
        except anthropic.APIError as e:
            res = {"type": "errored", "error": {"type": type(e).__name__, "message": str(e)}}
        return {"custom_id": r["custom_id"], "result": res}

    counts = {"succeeded": 0, "errored": 0}
    with ThreadPoolExecutor(workers) as ex, open(out, "a") as f:
        futs = [ex.submit(one, r) for r in todo]
        for n, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            counts[rec["result"]["type"]] += 1
            with lock:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
                f.flush()
            if n % 100 == 0:
                print(f"{n}/{len(todo)} {counts}", flush=True)
    return {"skipped_already_done": len(done), **counts}
