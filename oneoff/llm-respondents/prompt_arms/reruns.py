"""The two reruns approved on ben-domingue/irw#1715 (2026-12-26).

1. deepseek: deepseek_v41, whole form, three arms; only max_tokens differs from December.
2. reversals: q5, q10, q12, q14 asked alone and the whole form, four models, with the
   option order printed or reversed. One order per (arm, replicate), 20/20, the same for
   every model, item and mode, so each whole-form/item-alone pair shares its order.

Usage (from oneoff/llm-respondents/):
    python -m prompt_arms.reruns         # dry run: no key, no network
    python -m prompt_arms.reruns --run   # PAID calls, resumable, 5 USD cap in total
"""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, replace
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

from .design import (
    DATA_DIR,
    N_REPLICATES,
    PROFILES_DESIGN_CSV,
    PROMPT_ARMS,
    RAW_DIR,
    Form,
    ModelSpec,
    RequestSpec,
    build_request_specs,
    load_form,
    load_models,
)
from .runner import (
    MAX_JSON_RETRIES,
    SpendGuard,
    build_provider_request,
    execute_single_request,
    load_existing_results,
)

CAP_USD = 5.0
ORDER_SEED = 20261226
ITEMS = ("q5", "q10", "q12", "q14")
REVERSAL_MODELS = ("sonnet55", "haiku55", "glm54", "qwen4_35b")
DEEPSEEK = "deepseek_v41"
DEEPSEEK_MAX_TOKENS = 4096
MAX_TRIES = MAX_JSON_RETRIES + 1  # tries of one request that can be billed
NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)  # nothing left the Mac
MAYBE_BILLED = {408, 500, 502, 504, 524}  # the model may have done the work before the gateway gave up
RERUN_RAW = RAW_DIR / "reruns"
USAGE_CSV = DATA_DIR / "psychotools_conspiracist__prompt_arms_usage.csv"


@dataclass(frozen=True)
class Planned:
    run: str
    spec: RequestSpec
    option_order: str


def order_assignment(seed: int = ORDER_SEED) -> dict[tuple[str, int], str]:
    """(arm, replicate) -> 'printed' | 'reversed', 20/20 within each arm."""
    rng = np.random.default_rng(seed)
    out: dict[tuple[str, int], str] = {}
    for arm in PROMPT_ARMS:
        rev = set((rng.permutation(N_REPLICATES)[: N_REPLICATES // 2] + 1).tolist())
        for rep in range(1, N_REPLICATES + 1):
            out[(arm, rep)] = "reversed" if rep in rev else "printed"
    return out


def reversed_form(form: Form) -> Form:
    """The same form with the options listed backwards everywhere they are listed.

    That is the scale sentence in the instructions, the options line and the schema
    enum ('decline to answer' stays last). option_resp is keyed by option text, so
    answers still map to the original scale.
    """
    scale = "; ".join(form.options[form.items[0]])
    text = form.instructions or ""
    start = text.lower().find(scale.lower())
    if start < 0 or any(form.options[i] != form.options[form.items[0]] for i in form.items):
        raise ValueError("expected one scale, shared by all items and listed in the instructions")
    printed = text[start : start + len(scale)]
    return replace(
        form,
        instructions=text.replace(printed, "; ".join(reversed(printed.split("; ")))),
        options={i: list(reversed(v)) for i, v in form.options.items()},
    )


def load_profiles() -> pd.DataFrame:
    return pd.read_csv(PROFILES_DESIGN_CSV, keep_default_na=False)


def build_plan(
    form: Form | None = None,
    models: list[ModelSpec] | None = None,
    profiles_df: pd.DataFrame | None = None,
) -> list[Planned]:
    form = form or load_form()
    by_label = {m.label: m for m in (models or load_models())}
    profiles_df = load_profiles() if profiles_df is None else profiles_df

    deepseek = replace(by_label[DEEPSEEK], max_tokens=DEEPSEEK_MAX_TOKENS)
    plan = [
        Planned("deepseek", s, "printed")
        for s in build_request_specs(form, [deepseek], profiles_df, modes=("whole_form",))
    ]
    rmodels = [by_label[lbl] for lbl in REVERSAL_MODELS]
    printed = build_request_specs(form, rmodels, profiles_df)
    backwards = build_request_specs(reversed_form(form), rmodels, profiles_df)
    orders = order_assignment()
    for p, b in zip(printed, backwards):
        if p.mode == "item_alone" and p.item not in ITEMS:
            continue
        order = orders[(p.prompt_arm, p.replicate)]
        plan.append(Planned("reversals", p if order == "printed" else b, order))
    return plan


def december_usage(path: Path = USAGE_CSV) -> dict[tuple[str, str, str], dict[str, float]]:
    """(model, arm, mode) -> December input tokens and cost per request."""
    out = {}
    for r in pd.read_csv(path).itertuples():
        out[(r.model_label, r.prompt_arm, r.mode)] = {
            # failed December records carry no tokens, so divide by the successes
            "input_tokens": r.input_tokens / r.n_succeeded,
            # per planned request: the December total, repeats included, over the plan
            "cost_usd": r.cost_usd / (N_REPLICATES * (1 if r.mode == "whole_form" else 15)),
        }
    return out


def one_try_usd(spec: RequestSpec, input_tokens: float) -> float:
    m = spec.model
    return (input_tokens * m.input_per_mtok + m.max_tokens * m.output_per_mtok) / 1e6


def cost_table(plan: list[Planned]) -> pd.DataFrame:
    usage = december_usage()
    rows = []
    for p in plan:
        s = p.spec
        u = usage[(s.model.label, s.prompt_arm, s.mode)]
        ceiling = one_try_usd(s, u["input_tokens"])
        rows.append(
            {
                "run": p.run,
                "model": s.model.label,
                "max_tokens": s.model.max_tokens,
                "requests": 1,
                "item_alone": int(s.mode == "item_alone"),
                "whole_form": int(s.mode == "whole_form"),
                "december_usd": u["cost_usd"],
                "max_usd_1_try": ceiling,
                "max_usd_3_tries": MAX_TRIES * ceiling,
            }
        )
    return pd.DataFrame(rows).groupby(["run", "model", "max_tokens"], sort=False, as_index=False).sum()


def dry_run_text(plan: list[Planned]) -> str:
    table = cost_table(plan)
    money = ["december_usd", "max_usd_1_try", "max_usd_3_tries"]
    total = table[["requests", "item_alone", "whole_form", *money]].sum()
    lines = [
        "DRY RUN: nothing is sent. Add --run to make the paid calls.",
        "",
        table.to_string(index=False, formatters={c: "{:.3f}".format for c in money}),
        "",
    ]
    for run, sub in table.groupby("run", sort=False):
        lines.append(
            f"{run}: {sub.requests.sum()} requests ({sub.item_alone.sum()} item alone, "
            f"{sub.whole_form.sum()} whole form), December cost of the same requests "
            f"${sub.december_usd.sum():.2f}, ceiling ${sub.max_usd_1_try.sum():.2f} "
            f"(1 try each) / ${sub.max_usd_3_tries.sum():.2f} (3 tries each)"
        )
    lines += [
        f"total: {int(total.requests)} requests, December cost ${total.december_usd:.2f}, "
        f"ceiling ${total.max_usd_1_try:.2f} / ${total.max_usd_3_tries:.2f}",
        f"hard cap: ${CAP_USD:.2f} in total over all runs and resumes; a request is sent only "
        "if its ceiling still fits under the cap",
    ]
    orders = order_assignment()
    for arm in PROMPT_ARMS:
        rev = sum(orders[(arm, r)] == "reversed" for r in range(1, N_REPLICATES + 1))
        lines.append(f"option order, {arm}: {N_REPLICATES - rev} printed, {rev} reversed (seed {ORDER_SEED})")
    return "\n".join(lines)


def _is_number(x) -> bool:
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _has_usage(data, provider: str) -> bool:
    """Whether the runner can price this reply: Wiro's cost, or the provider's own token counts."""
    u = data.get("usage") if isinstance(data, dict) else None
    if not isinstance(u, dict):
        return False
    if provider == "anthropic":
        names = ("input_tokens", "output_tokens")
    else:
        names = ("cost",) if u.get("cost") is not None else ("prompt_tokens", "completion_tokens")
    return all(_is_number(u.get(n)) for n in names)


def _cut_off(data, max_tokens: int) -> bool:
    """Whether the reply stopped at the output limit."""
    try:
        stop = data.get("stop_reason") or ((data.get("choices") or [{}])[0] or {}).get("finish_reason")
        u = data.get("usage") or {}
        out = u.get("output_tokens") or u.get("completion_tokens") or 0
        return stop in ("max_tokens", "length") or out >= max_tokens
    except (AttributeError, TypeError, KeyError, IndexError):
        return False


class _Recorder:
    """httpx client for one request: keeps every reply and stops after MAX_TRIES billable tries."""

    def __init__(self, client: httpx.Client, provider: str) -> None:
        self.client = client
        self.provider = provider
        self.tries: list[dict] = []
        self.billable = 0
        self.unpriced = 0  # billable tries with no usage figures: charged at the ceiling
        self.cut_off = 0

    def post(self, url, headers, json):
        if self.billable >= MAX_TRIES:
            raise httpx.TransportError("billable try limit")
        try:
            resp = self.client.post(url, headers=headers, json=json)
        except httpx.RequestError as exc:  # TransportError, DecodingError
            self.tries.append({"status": None, "error": type(exc).__name__})
            if not isinstance(exc, NOT_SENT):  # sent but no reply: it may still be billed
                self.billable += 1
                self.unpriced += 1
            raise
        ok = resp.status_code == 200
        if ok:
            try:
                data = resp.json()
            except ValueError:
                data = None
            self.billable += 1
            self.unpriced += not _has_usage(data, self.provider)
            self.cut_off += _cut_off(data, json["max_tokens"])
        elif resp.status_code in MAYBE_BILLED:
            self.billable += 1
            self.unpriced += 1
        self.tries.append({"status": resp.status_code, "text": resp.text if ok else resp.text[:200]})
        return resp


def _one(client, p: Planned, in_tok: float, env, sleep_fn) -> tuple[dict, dict]:
    spec = p.spec
    rec_client = _Recorder(client, spec.model.provider)
    try:
        rec = execute_single_request(
            rec_client, spec, SpendGuard(max_usd=math.inf), env=env, sleep_fn=sleep_fn
        )
        unpriced = rec_client.unpriced
    except Exception as exc:  # e.g. "usage": null: the runner raises, the request may be paid
        rec = {
            "custom_id": spec.custom_id,
            "model_label": spec.model.label,
            "model_id": spec.model.model_id,
            "provider": spec.model.provider,
            "prompt_arm": spec.prompt_arm,
            "mode": spec.mode,
            "replicate": spec.replicate,
            "profile_id": spec.profile_id,
            "item": spec.item,
            "answers": {},
            "usage": {"input_tokens": 0, "output_tokens": 0, "thoughts_tokens": 0, "raw_cost": None},
            "cost_usd": 0.0,
            "elapsed_s": None,
            "stop_reason": None,
            "error": type(exc).__name__,
        }
        unpriced = rec_client.billable  # the runner's own count of the cost is lost
    rec.update(
        run=p.run,
        option_order=p.option_order,
        max_tokens=spec.model.max_tokens,
        prompt_hash=spec.prompt_hash,
        cut_off_tries=rec_client.cut_off,
        unpriced_usd=round(unpriced * one_try_usd(spec, 2 * in_tok), 8),
    )
    raw = {
        "custom_id": spec.custom_id,
        "request": build_provider_request(spec, env=env)[2],  # body only, never the headers
        "tries": rec_client.tries,
    }
    return rec, raw


def read_jsonl(path: Path) -> list[dict]:
    """Records of one JSONL file; a line cut off mid-write is skipped with a warning."""
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            print(f"[reruns] skipped a broken line: {path}:{n}")
    return out


def run_plan(
    plan: list[Planned],
    raw_dir: Path = RERUN_RAW,
    workers: int = 12,
    cap_usd: float = CAP_USD,
    transport: httpx.BaseTransport | None = None,
    env: dict[str, str] | None = None,
    sleep_fn=time.sleep,
) -> dict:
    """Send what has no successful record yet, never letting the worst case pass the cap."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for path in raw_dir.glob("*.jsonl"):  # after a cut-off write, start on a new line
        text = path.read_bytes()
        if text and not text.endswith(b"\n"):
            with path.open("ab") as fh:  # append only: never rewrite paid records
                fh.write(b"\n")
    done: set[str] = set()
    for label in {p.spec.model.label for p in plan}:
        done |= load_existing_results(raw_dir, label)[0]
    earlier = [rec for path in raw_dir.glob("*__results.jsonl") for rec in read_jsonl(path)]
    spent = sum(rec["cost_usd"] + rec.get("unpriced_usd", 0.0) for rec in earlier)
    tried = {rec["custom_id"] for rec in earlier}
    # earlier failures go last: they must not fill the first wave and stop the run
    pending = sorted((p for p in plan if p.spec.custom_id not in done), key=lambda p: p.spec.custom_id in tried)
    for p in {p.spec.model.provider: p for p in pending}.values():
        build_provider_request(p.spec, env=env)  # a missing key fails here, before any call
    usage = december_usage()
    tokens_in = lambda s: usage[(s.model.label, s.prompt_arm, s.mode)]["input_tokens"]
    counts = {"planned": len(plan), "already_done": len(plan) - len(pending), "succeeded": 0, "errored": 0}

    write_lock = threading.Lock()

    def work(p: Planned) -> dict:
        rec, raw = _one(client, p, tokens_in(p.spec), env, sleep_fn)
        with write_lock:  # written by the worker, so Ctrl-C in the main thread loses no paid reply
            for name, obj in (("raw", raw), ("results", rec)):
                with open(raw_dir / f"{rec['model_label']}__{name}.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(obj) + "\n")
        return rec

    timeout = httpx.Timeout(300.0)  # 4096-token replies are slow; a timeout may still be billed
    with httpx.Client(timeout=timeout, transport=transport) as client, ThreadPoolExecutor(workers) as pool:
        i = 0
        while i < len(pending):
            wave: list[Planned] = []
            reserved = 0.0
            while i < len(pending) and len(wave) < workers:
                s = pending[i].spec
                worst = MAX_TRIES * one_try_usd(s, 2 * tokens_in(s))  # 2x: margin on the input
                if spent + reserved + worst > cap_usd:
                    break
                wave.append(pending[i])
                reserved += worst
                i += 1
            if not wave:
                print(f"[reruns] stopped at the cap: ${spent:.4f} of ${cap_usd:.2f} spent")
                break
            failed: list[str] = []
            for fut in as_completed([pool.submit(work, p) for p in wave]):
                rec = fut.result()
                spent += rec["cost_usd"] + rec["unpriced_usd"]
                counts["succeeded" if rec["error"] is None else "errored"] += 1
                if rec["error"] is not None:
                    failed.append(rec["error"])
            sent = counts["succeeded"] + counts["errored"]
            if sent % 120 < workers or i >= len(pending):
                print(f"[reruns] {sent}/{len(pending)} errors={counts['errored']} spent=${spent:.4f}", flush=True)
            if len(failed) == len(wave):  # wrong key, empty account or no connection
                print(f"[reruns] stopped: every request of a wave failed ({failed[-1]})", flush=True)
                break
    counts["not_sent"] = len(pending) - counts["succeeded"] - counts["errored"]
    counts["spent_usd"] = round(spent, 6)
    return counts


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="The two approved reruns. Without --run: a dry run.")
    ap.add_argument("--run", action="store_true", help="make the PAID API calls")
    args = ap.parse_args(argv)
    plan = build_plan()
    if not args.run:
        print(dry_run_text(plan))
        return
    signal.signal(signal.SIGTERM, signal.default_int_handler)  # like Ctrl-C: keeps replies in flight
    RERUN_RAW.mkdir(parents=True, exist_ok=True)
    with open(RERUN_RAW / ".lock", "w") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("[reruns] another run is still alive; two runs would each have their own cap")
        print(json.dumps(run_plan(plan), indent=2))
    print("Next: python -m prompt_arms.reversals")


if __name__ == "__main__":
    main()
