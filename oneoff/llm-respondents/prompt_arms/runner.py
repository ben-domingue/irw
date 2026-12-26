"""Multi-provider concurrent runner for the prompt-arms GCBS study.

Supports Anthropic Messages API, Gemini Developer API, and Wiro OpenAI-compatible
chat completions over httpx with resumable per-model JSONL logging, transient
HTTP and invalid-JSON retries, strict per-provider spend caps, and IRW long-CSV
export.

Reads API credentials ONLY from os.environ (ANTHROPIC_API_KEY, GEMINI_API_KEY,
WIRO_API_KEY, WIRO_API_SECRET) and never logs keys or authorization headers.

Usage:
    python -m prompt_arms.runner --provider {anthropic|gemini|wiro|all} \
        [--models label1,label2] [--arms neutral,persona,placebo] \
        [--modes whole_form,item_alone] [--workers 12] [--max-usd 25.0] \
        [--limit N] [--export-only]
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import httpx
import pandas as pd

from .design import (
    DATA_DIR,
    DECLINE,
    MODES,
    PROMPT_ARMS,
    PROFILES_DESIGN_CSV,
    RAW_DIR,
    Form,
    ModelSpec,
    RequestSpec,
    answer_key,
    build_profiles_df,
    build_request_specs,
    load_form,
    load_models,
    write_profiles_design,
)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
GEMINI_URL_TMPL = "https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
WIRO_URL = "https://llm.wiro.ai/v1/chat/completions"

TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504, 529}
MAX_HTTP_RETRIES = 5
MAX_JSON_RETRIES = 2
DEFAULT_TIMEOUT_S = 120.0


def strip_additional_properties(schema: Any) -> Any:
    """Recursively remove 'additionalProperties' keys for Gemini responseJsonSchema."""
    if isinstance(schema, dict):
        return {
            k: strip_additional_properties(v)
            for k, v in schema.items()
            if k != "additionalProperties"
        }
    if isinstance(schema, list):
        return [strip_additional_properties(x) for x in schema]
    return copy.deepcopy(schema)


def _extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from model text, tolerating optional markdown code fences."""
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*```$", "", s)
        s = s.strip()
    obj = json.loads(s)
    if not isinstance(obj, dict):
        raise ValueError("Parsed JSON is not an object")
    return obj


def _validate_answers(obj: dict[str, Any], schema: dict[str, Any]) -> dict[str, str]:
    """Validate that required keys are present and every answer is a string."""
    required = schema.get("required", [])
    missing = [k for k in required if k not in obj]
    if missing:
        raise ValueError(f"Missing required keys: {missing[:5]}")
    out: dict[str, str] = {}
    for k in required:
        v = obj[k]
        if not isinstance(v, str):
            raise ValueError(f"Key {k} has non-string value")
        out[k] = v
    return out


def build_provider_request(
    req: RequestSpec,
    env: dict[str, str] | None = None,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    """Build (url, headers, json_body) for a single RequestSpec."""
    e = os.environ if env is None else env
    m = req.model

    if m.provider == "anthropic":
        key = e.get("ANTHROPIC_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY in environment")
        headers = {
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        output_cfg: dict[str, Any] = {
            "format": {"type": "json_schema", "schema": req.schema}
        }
        if m.effort:
            output_cfg["effort"] = m.effort
        body: dict[str, Any] = {
            "model": m.model_id,
            "max_tokens": m.max_tokens,
            "system": req.system_prompt,
            "messages": [{"role": "user", "content": req.user_prompt}],
            "output_config": output_cfg,
        }
        if m.thinking == "adaptive":
            body["thinking"] = {"type": "adaptive"}
        return ANTHROPIC_URL, headers, body

    if m.provider == "gemini":
        key = e.get("GEMINI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Missing GEMINI_API_KEY in environment")
        url = GEMINI_URL_TMPL.format(model_id=m.model_id)
        headers = {
            "x-goog-api-key": key,
            "content-type": "application/json",
        }
        gen_cfg: dict[str, Any] = {
            "responseMimeType": "application/json",
            "responseJsonSchema": strip_additional_properties(req.schema),
            "maxOutputTokens": m.max_tokens,
        }
        if m.thinking and m.thinking.lower() != "none":
            gen_cfg["thinkingConfig"] = {"thinkingLevel": m.thinking.upper()}
        body = {
            "systemInstruction": {"parts": [{"text": req.system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": req.user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        return url, headers, body

    if m.provider == "wiro":
        api_key = e.get("WIRO_API_KEY", "").strip()
        api_secret = e.get("WIRO_API_SECRET", "").strip()
        if not api_key or not api_secret:
            raise RuntimeError("Missing WIRO_API_KEY or WIRO_API_SECRET in environment")
        headers = {
            "Authorization": f"Bearer {api_key}:{api_secret}",
            "content-type": "application/json",
        }
        body = {
            "model": m.model_id,
            "messages": [
                {"role": "system", "content": req.system_prompt},
                {"role": "user", "content": req.user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "resp",
                    "strict": True,
                    "schema": req.schema,
                },
            },
            "max_tokens": m.max_tokens,
        }
        return WIRO_URL, headers, body

    raise ValueError(f"Unsupported provider {m.provider!r}")


def parse_provider_response(
    model: ModelSpec,
    data: dict[str, Any],
    schema: dict[str, Any],
) -> tuple[dict[str, str], dict[str, Any], float, str | None]:
    """Parse provider JSON payload -> (answers, usage, cost_usd, stop_reason)."""
    if model.provider == "anthropic":
        stop_reason = data.get("stop_reason")
        u = data.get("usage", {})
        in_tok = int(u.get("input_tokens", 0) or 0)
        cache_create = int(u.get("cache_creation_input_tokens", 0) or 0)
        cache_read = int(u.get("cache_read_input_tokens", 0) or 0)
        out_tok = int(u.get("output_tokens", 0) or 0)
        usage = {
            "input_tokens": in_tok + cache_create + cache_read,
            "output_tokens": out_tok,
            "thoughts_tokens": 0,
            "raw_cost": None,
        }
        cost = (
            (in_tok + cache_create + 0.1 * cache_read) * model.input_per_mtok
            + out_tok * model.output_per_mtok
        ) / 1e6
        if stop_reason == "refusal":
            return {}, usage, cost, "refusal"
        text = "".join(
            b.get("text", "")
            for b in data.get("content", [])
            if isinstance(b, dict) and b.get("type") == "text"
        )
        answers = _validate_answers(_extract_json_object(text), schema)
        return answers, usage, cost, stop_reason

    if model.provider == "gemini":
        um = data.get("usageMetadata", {})
        in_tok = int(um.get("promptTokenCount", 0) or 0)
        cand_tok = int(um.get("candidatesTokenCount", 0) or 0)
        thoughts_tok = int(um.get("thoughtsTokenCount", 0) or 0)
        billable_out = cand_tok + thoughts_tok
        usage = {
            "input_tokens": in_tok,
            "output_tokens": billable_out,
            "thoughts_tokens": thoughts_tok,
            "candidates_tokens": cand_tok,
            "raw_cost": None,
        }
        cost = (in_tok * model.input_per_mtok + billable_out * model.output_per_mtok) / 1e6

        cands = data.get("candidates") or []
        if not cands:
            block = (data.get("promptFeedback") or {}).get("blockReason")
            if block:
                return {}, usage, cost, f"blocked:{block}"
            raise ValueError("Gemini response had no candidates")
        cand = cands[0]
        finish = cand.get("finishReason")
        if finish in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT", "BLOCKLIST"):
            return {}, usage, cost, f"refusal:{finish}"
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and "text" in p and not p.get("thought", False)
        )
        answers = _validate_answers(_extract_json_object(text), schema)
        return answers, usage, cost, finish

    if model.provider == "wiro":
        u = data.get("usage", {})
        in_tok = int(u.get("prompt_tokens", 0) or 0)
        out_tok = int(u.get("completion_tokens", 0) or 0)
        raw_cost = u.get("cost")
        if raw_cost is not None:
            cost = float(raw_cost)
        else:
            cost = (in_tok * model.input_per_mtok + out_tok * model.output_per_mtok) / 1e6
        usage = {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "thoughts_tokens": 0,
            "raw_cost": float(raw_cost) if raw_cost is not None else None,
        }
        choices = data.get("choices") or []
        if not choices:
            raise ValueError("Wiro response had no choices")
        ch = choices[0]
        finish = ch.get("finish_reason")
        msg = ch.get("message") or {}
        if msg.get("refusal"):
            return {}, usage, cost, "refusal"
        text = msg.get("content") or ""
        answers = _validate_answers(_extract_json_object(text), schema)
        return answers, usage, cost, finish

    raise ValueError(f"Unsupported provider {model.provider!r}")


def _retry_delay(attempt: int, retry_after: str | None = None, base: float = 1.5) -> float:
    if retry_after:
        try:
            val = float(retry_after)
            if 0 < val <= 60:
                return val
        except ValueError:
            pass
    return min(30.0, base * (2 ** attempt) + random.uniform(0.0, 0.5))


def load_existing_results(raw_dir: Path, model_label: str) -> tuple[set[str], float]:
    """Return (succeeded custom_ids, prior cumulative cost_usd) from raw/<label>__results.jsonl."""
    path = raw_dir / f"{model_label}__results.jsonl"
    if not path.exists():
        return set(), 0.0
    succeeded: set[str] = set()
    prior_cost = 0.0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            prior_cost += float(rec.get("cost_usd", 0.0) or 0.0)
            if rec.get("error") is None:
                succeeded.add(str(rec["custom_id"]))
    return succeeded, prior_cost


class SpendGuard:
    """Thread-safe per-provider cumulative USD spend tracker and hard stop."""

    def __init__(self, max_usd: float, initial_spend: dict[str, float] | None = None) -> None:
        self.max_usd = float(max_usd)
        self._lock = threading.Lock()
        self._spend: dict[str, float] = dict(initial_spend or {})
        self._tripped: set[str] = {
            p for p, v in self._spend.items() if v >= self.max_usd
        }

    def is_tripped(self, provider: str) -> bool:
        with self._lock:
            return provider in self._tripped or self._spend.get(provider, 0.0) >= self.max_usd

    def add(self, provider: str, cost_usd: float) -> float:
        with self._lock:
            new_total = self._spend.get(provider, 0.0) + max(0.0, float(cost_usd))
            self._spend[provider] = new_total
            if new_total >= self.max_usd:
                self._tripped.add(provider)
            return new_total

    def total(self, provider: str) -> float:
        with self._lock:
            return self._spend.get(provider, 0.0)

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return dict(self._spend)


def execute_single_request(
    client: httpx.Client,
    req: RequestSpec,
    spend_guard: SpendGuard,
    env: dict[str, str] | None = None,
    sleep_fn=time.sleep,
) -> dict[str, Any] | None:
    """Execute one request with transient HTTP retries and invalid-JSON retries.

    Returns a record dict to append to JSONL, or None if skipped due to budget cap.
    """
    provider = req.model.provider
    if spend_guard.is_tripped(provider):
        return None

    url, headers, body = build_provider_request(req, env=env)
    t0 = time.monotonic()
    total_cost = 0.0
    last_usage: dict[str, Any] = {
        "input_tokens": 0,
        "output_tokens": 0,
        "thoughts_tokens": 0,
        "raw_cost": None,
    }
    last_error: str | None = None
    last_stop: str | None = None

    for json_attempt in range(MAX_JSON_RETRIES + 1):
        if spend_guard.is_tripped(provider):
            return None

        resp_data: dict[str, Any] | None = None
        for http_attempt in range(MAX_HTTP_RETRIES):
            if spend_guard.is_tripped(provider):
                return None
            try:
                resp = client.post(url, headers=headers, json=body)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"transport_error:{type(exc).__name__}"
                if http_attempt < MAX_HTTP_RETRIES - 1:
                    sleep_fn(_retry_delay(http_attempt))
                    continue
                break

            if resp.status_code == 200:
                try:
                    resp_data = resp.json()
                    break
                except Exception as exc:
                    last_error = f"http_200_bad_json:{type(exc).__name__}"
                    if http_attempt < MAX_HTTP_RETRIES - 1:
                        sleep_fn(_retry_delay(http_attempt))
                        continue
                    break

            if resp.status_code in TRANSIENT_STATUS_CODES:
                last_error = f"http_{resp.status_code}"
                if http_attempt < MAX_HTTP_RETRIES - 1:
                    sleep_fn(_retry_delay(http_attempt, resp.headers.get("retry-after")))
                    continue
                break

            # Non-retryable HTTP error: record status + short safe snippet only
            snippet = resp.text[:200].replace("\n", " ")
            last_error = f"http_{resp.status_code}:{snippet}"
            break

        if resp_data is None:
            # HTTP layer exhausted
            return {
                "custom_id": req.custom_id,
                "model_label": req.model.label,
                "model_id": req.model.model_id,
                "provider": provider,
                "prompt_arm": req.prompt_arm,
                "mode": req.mode,
                "replicate": req.replicate,
                "profile_id": req.profile_id,
                "item": req.item,
                "answers": {},
                "usage": last_usage,
                "cost_usd": round(total_cost, 8),
                "elapsed_s": round(time.monotonic() - t0, 3),
                "stop_reason": last_stop,
                "error": last_error or "http_failed",
            }

        try:
            answers, usage, call_cost, stop_reason = parse_provider_response(
                req.model, resp_data, req.schema
            )
            total_cost += call_cost
            spend_guard.add(provider, call_cost)
            last_usage = usage
            last_stop = stop_reason
            return {
                "custom_id": req.custom_id,
                "model_label": req.model.label,
                "model_id": req.model.model_id,
                "provider": provider,
                "prompt_arm": req.prompt_arm,
                "mode": req.mode,
                "replicate": req.replicate,
                "profile_id": req.profile_id,
                "item": req.item,
                "answers": answers,
                "usage": usage,
                "cost_usd": round(total_cost, 8),
                "elapsed_s": round(time.monotonic() - t0, 3),
                "stop_reason": stop_reason,
                "error": None,
            }
        except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
            # Still account for tokens/cost consumed on invalid JSON attempt
            try:
                if provider == "anthropic":
                    u = resp_data.get("usage", {})
                    c = (
                        int(u.get("input_tokens", 0) or 0) * req.model.input_per_mtok
                        + int(u.get("output_tokens", 0) or 0) * req.model.output_per_mtok
                    ) / 1e6
                elif provider == "gemini":
                    um = resp_data.get("usageMetadata", {})
                    out_t = int(um.get("candidatesTokenCount", 0) or 0) + int(
                        um.get("thoughtsTokenCount", 0) or 0
                    )
                    c = (
                        int(um.get("promptTokenCount", 0) or 0) * req.model.input_per_mtok
                        + out_t * req.model.output_per_mtok
                    ) / 1e6
                else:
                    u = resp_data.get("usage", {})
                    c = (
                        float(u["cost"])
                        if u.get("cost") is not None
                        else (
                            int(u.get("prompt_tokens", 0) or 0) * req.model.input_per_mtok
                            + int(u.get("completion_tokens", 0) or 0) * req.model.output_per_mtok
                        )
                        / 1e6
                    )
                total_cost += c
                spend_guard.add(provider, c)
            except Exception:
                pass
            last_error = f"invalid_json:{type(exc).__name__}:{str(exc)[:120]}"
            if json_attempt < MAX_JSON_RETRIES:
                sleep_fn(0.5 * (json_attempt + 1))
                continue

    return {
        "custom_id": req.custom_id,
        "model_label": req.model.label,
        "model_id": req.model.model_id,
        "provider": provider,
        "prompt_arm": req.prompt_arm,
        "mode": req.mode,
        "replicate": req.replicate,
        "profile_id": req.profile_id,
        "item": req.item,
        "answers": {},
        "usage": last_usage,
        "cost_usd": round(total_cost, 8),
        "elapsed_s": round(time.monotonic() - t0, 3),
        "stop_reason": last_stop,
        "error": last_error or "invalid_json",
    }


def run_batch(
    requests: list[RequestSpec],
    raw_dir: Path = RAW_DIR,
    workers: int = 12,
    max_usd: float = 25.0,
    limit: int | None = None,
    transport: httpx.BaseTransport | None = None,
    env: dict[str, str] | None = None,
    sleep_fn=time.sleep,
) -> dict[str, Any]:
    """Run all pending requests concurrently with resumability and live spend cap."""
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Load prior progress and cumulative spend per provider
    model_labels = sorted({r.model.label for r in requests})
    label_to_provider = {r.model.label: r.model.provider for r in requests}
    succeeded_by_label: dict[str, set[str]] = {}
    initial_spend: dict[str, float] = {}

    for lbl in model_labels:
        done_ids, prior_cost = load_existing_results(raw_dir, lbl)
        succeeded_by_label[lbl] = done_ids
        prov = label_to_provider[lbl]
        initial_spend[prov] = initial_spend.get(prov, 0.0) + prior_cost

    pending = [
        r for r in requests if r.custom_id not in succeeded_by_label[r.model.label]
    ]
    skipped_already_done = len(requests) - len(pending)
    if limit is not None:
        pending = pending[:limit]

    spend_guard = SpendGuard(max_usd=max_usd, initial_spend=initial_spend)
    file_locks = {lbl: threading.Lock() for lbl in model_labels}
    counts = {
        "total_planned": len(requests),
        "skipped_already_done": skipped_already_done,
        "submitted": 0,
        "succeeded": 0,
        "errored": 0,
        "skipped_budget": 0,
    }

    if not pending:
        return {**counts, "spend_by_provider": spend_guard.snapshot()}

    client_kwargs: dict[str, Any] = {"timeout": httpx.Timeout(DEFAULT_TIMEOUT_S)}
    if transport is not None:
        client_kwargs["transport"] = transport

    # Submit in waves of size `workers` so a tripped spend guard halts submission promptly
    with httpx.Client(**client_kwargs) as client, ThreadPoolExecutor(max_workers=workers) as pool:
        idx = 0
        n_pend = len(pending)
        while idx < n_pend:
            wave: list[RequestSpec] = []
            while idx < n_pend and len(wave) < workers:
                req = pending[idx]
                idx += 1
                if spend_guard.is_tripped(req.model.provider):
                    counts["skipped_budget"] += 1
                    continue
                wave.append(req)
            if not wave:
                continue

            futs = {
                pool.submit(
                    execute_single_request, client, req, spend_guard, env, sleep_fn
                ): req
                for req in wave
            }
            counts["submitted"] += len(futs)
            for fut in as_completed(futs):
                req = futs[fut]
                rec = fut.result()
                if rec is None:
                    counts["skipped_budget"] += 1
                    continue
                out_path = raw_dir / f"{req.model.label}__results.jsonl"
                with file_locks[req.model.label]:
                    with open(out_path, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec) + "\n")
                        fh.flush()
                if rec.get("error") is None:
                    counts["succeeded"] += 1
                else:
                    counts["errored"] += 1

            done_so_far = counts["succeeded"] + counts["errored"]
            if done_so_far > 0 and (done_so_far % 100 < workers or idx >= n_pend):
                spend_str = ", ".join(
                    f"{p}=${v:.4f}" for p, v in sorted(spend_guard.snapshot().items())
                )
                print(
                    f"[runner] progress {done_so_far}/{n_pend} "
                    f"(ok={counts['succeeded']} err={counts['errored']} "
                    f"budget_skip={counts['skipped_budget']}) spend: {spend_str}",
                    flush=True,
                )

    return {**counts, "spend_by_provider": spend_guard.snapshot()}


def export_irw_csvs(
    form: Form,
    models: list[ModelSpec],
    raw_dir: Path = RAW_DIR,
    data_dir: Path = DATA_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read all raw/<label>__results.jsonl and export IRW long, usage, and refusal CSVs."""
    data_dir.mkdir(parents=True, exist_ok=True)
    by_cid: dict[str, dict[str, Any]] = {}
    all_records: list[dict[str, Any]] = []

    for m in models:
        path = raw_dir / f"{m.label}__results.jsonl"
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:  # cut off mid-write, as in load_existing_results
                    continue
                all_records.append(rec)
                cid = str(rec["custom_id"])
                # Prefer succeeded record over earlier errored attempt; latest wins on ties
                prev = by_cid.get(cid)
                if prev is None or rec.get("error") is None or prev.get("error") is not None:
                    by_cid[cid] = rec

    long_rows: list[dict[str, Any]] = []
    refusal_rows: list[dict[str, Any]] = []
    usage_rows: list[dict[str, Any]] = []

    for rec in all_records:
        u = rec.get("usage") or {}
        usage_rows.append(
            {
                "model_label": rec["model_label"],
                "model_id": rec["model_id"],
                "provider": rec["provider"],
                "prompt_arm": rec["prompt_arm"],
                "mode": rec["mode"],
                "n_requests": 1,
                "n_succeeded": 1 if rec.get("error") is None else 0,
                "n_errors": 0 if rec.get("error") is None else 1,
                "input_tokens": int(u.get("input_tokens", 0) or 0),
                "output_tokens": int(u.get("output_tokens", 0) or 0),
                "thoughts_tokens": int(u.get("thoughts_tokens", 0) or 0),
                "cost_usd": float(rec.get("cost_usd", 0.0) or 0.0),
            }
        )

    for cid, rec in by_cid.items():
        model_label = rec["model_label"]
        model_id = rec["model_id"]
        provider = rec["provider"]
        prompt_arm = rec["prompt_arm"]
        mode = rec["mode"]
        replicate = int(rec["replicate"])
        profile_id = str(rec.get("profile_id", ""))
        cov_arm = f"{prompt_arm}__{mode}"
        pid = f"{model_label}__{prompt_arm}__r{replicate:02d}"

        if mode == "whole_form":
            items = form.items
            keys = [answer_key(k, len(items)) for k in range(1, len(items) + 1)]
        else:
            items = [str(rec["item"])]
            keys = ["answer"]

        err = rec.get("error")
        stop = rec.get("stop_reason")
        answers = rec.get("answers") or {}

        base_reason: str | None = None
        if err is not None:
            base_reason = str(err)
        elif stop and str(stop).startswith(("refusal", "blocked")):
            base_reason = str(stop)

        for key, item in zip(keys, items):
            raw_ans = answers.get(key) if isinstance(answers, dict) else None
            resp: int | None = None
            why = base_reason
            if why is None:
                if raw_ans is None:
                    why = "missing"
                else:
                    norm = str(raw_ans).strip().lower()
                    if norm == DECLINE:
                        why = "declined"
                    elif norm in form.option_resp[item]:
                        resp = form.option_resp[item][norm]
                    else:
                        why = "not_an_option"

            long_rows.append(
                {
                    "id": pid,
                    "item": item,
                    "resp": resp,
                    "cov_model": model_id,
                    "cov_model_label": model_label,
                    "cov_provider": provider,
                    "cov_prompt_arm": prompt_arm,
                    "cov_mode": mode,
                    "cov_arm": cov_arm,
                    "cov_replicate": replicate,
                    "cov_profile_id": profile_id,
                }
            )
            if why is not None:
                refusal_rows.append(
                    {
                        "id": pid,
                        "item": item,
                        "cov_model": model_id,
                        "cov_model_label": model_label,
                        "cov_provider": provider,
                        "cov_prompt_arm": prompt_arm,
                        "cov_mode": mode,
                        "cov_arm": cov_arm,
                        "cov_replicate": replicate,
                        "reason": why,
                        "raw_answer": raw_ans,
                        "custom_id": cid,
                    }
                )

    long_cols = [
        "id",
        "item",
        "resp",
        "cov_model",
        "cov_model_label",
        "cov_provider",
        "cov_prompt_arm",
        "cov_mode",
        "cov_arm",
        "cov_replicate",
        "cov_profile_id",
    ]
    long_df = pd.DataFrame(long_rows, columns=long_cols)
    if not long_df.empty:
        long_df["resp"] = long_df["resp"].astype("Int64")
        order = {it: i for i, it in enumerate(form.items)}
        long_df = (
            long_df.assign(_o=long_df["item"].map(order))
            .sort_values(["cov_arm", "cov_model_label", "cov_replicate", "_o"])
            .drop(columns="_o")
            .reset_index(drop=True)
        )

    refusal_cols = [
        "id",
        "item",
        "cov_model",
        "cov_model_label",
        "cov_provider",
        "cov_prompt_arm",
        "cov_mode",
        "cov_arm",
        "cov_replicate",
        "reason",
        "raw_answer",
        "custom_id",
    ]
    refusals_df = pd.DataFrame(refusal_rows, columns=refusal_cols)
    if not refusals_df.empty:
        refusals_df = refusals_df.sort_values(
            ["cov_arm", "cov_model_label", "cov_replicate", "item"]
        ).reset_index(drop=True)

    if usage_rows:
        usage_df = (
            pd.DataFrame(usage_rows)
            .groupby(["model_label", "model_id", "provider", "prompt_arm", "mode"], as_index=False)
            .sum()
            .sort_values(["provider", "model_label", "prompt_arm", "mode"])
            .reset_index(drop=True)
        )
    else:
        usage_df = pd.DataFrame(
            columns=[
                "model_label",
                "model_id",
                "provider",
                "prompt_arm",
                "mode",
                "n_requests",
                "n_succeeded",
                "n_errors",
                "input_tokens",
                "output_tokens",
                "thoughts_tokens",
                "cost_usd",
            ]
        )

    long_df.to_csv(data_dir / "psychotools_conspiracist__prompt_arms_llm.csv", index=False)
    usage_df.to_csv(data_dir / "psychotools_conspiracist__prompt_arms_usage.csv", index=False)
    refusals_df.to_csv(data_dir / "psychotools_conspiracist__prompt_arms_refusals.csv", index=False)
    return long_df, usage_df, refusals_df


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run prompt-arms GCBS experiments across providers.")
    p.add_argument(
        "--provider",
        choices=["anthropic", "gemini", "wiro", "all"],
        default="all",
        help="Provider to run.",
    )
    p.add_argument(
        "--models",
        default="",
        help="Optional comma-separated subset of model labels from models_prompt_arms.csv.",
    )
    p.add_argument(
        "--arms",
        default=",".join(PROMPT_ARMS),
        help="Comma-separated prompt arms to run (neutral,persona,placebo).",
    )
    p.add_argument(
        "--modes",
        default=",".join(MODES),
        help="Comma-separated administration modes to run (whole_form,item_alone).",
    )
    p.add_argument("--workers", type=int, default=12, help="Concurrent worker threads.")
    p.add_argument("--max-usd", type=float, default=25.0, help="Hard cumulative USD cap per provider.")
    p.add_argument("--limit", type=int, default=None, help="Optional cap on number of pending requests.")
    p.add_argument(
        "--export-only",
        action="store_true",
        help="Skip API calls and export IRW CSVs from existing raw JSONL files.",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    form = load_form()
    all_models = load_models()

    if not PROFILES_DESIGN_CSV.exists():
        profiles_df = write_profiles_design()
    else:
        profiles_df = pd.read_csv(PROFILES_DESIGN_CSV, keep_default_na=False)

    selected = all_models
    if args.provider != "all":
        selected = [m for m in selected if m.provider == args.provider]
    if args.models.strip():
        want = {s.strip() for s in args.models.split(",") if s.strip()}
        selected = [m for m in selected if m.label in want]
        unknown = want - {m.label for m in all_models}
        if unknown:
            raise SystemExit(f"Unknown model labels: {sorted(unknown)}")

    arms = tuple(a.strip() for a in args.arms.split(",") if a.strip())
    modes = tuple(m.strip() for m in args.modes.split(",") if m.strip())
    for a in arms:
        if a not in PROMPT_ARMS:
            raise SystemExit(f"Unknown prompt arm: {a!r}")
    for md in modes:
        if md not in MODES:
            raise SystemExit(f"Unknown mode: {md!r}")

    if not args.export_only:
        reqs = build_request_specs(form, selected, profiles_df, prompt_arms=arms, modes=modes)
        summary = run_batch(
            reqs,
            raw_dir=RAW_DIR,
            workers=args.workers,
            max_usd=args.max_usd,
            limit=args.limit,
        )
        print("Run summary:", json.dumps(summary, indent=2))

    long_df, usage_df, refusals_df = export_irw_csvs(form, all_models)
    print(
        f"Exported IRW long CSV ({len(long_df)} rows), "
        f"usage ({len(usage_df)} rows, total=${usage_df['cost_usd'].sum():.4f}), "
        f"refusals ({len(refusals_df)} rows)."
    )


if __name__ == "__main__":
    main()
