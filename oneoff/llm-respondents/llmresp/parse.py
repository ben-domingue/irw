"""raw/<table>/{requests,results}.jsonl -> IRW long format. Never calls the API."""
from __future__ import annotations

import json

import pandas as pd

from .forms import DECLINE, Form, answer_key


def _answer_text(msg: dict) -> str | None:
    for block in msg.get("content", []):
        if block.get("type") == "text":
            return block.get("text")
    return None


def parse(form: Form, requests: list[dict], results: list[dict]):
    """Return (long, log, usage). log has one row per NA response, with the reason."""
    by_id = {r["custom_id"]: r for r in results}
    rows, log, usage = [], [], []
    for req in requests:
        meta = req["meta"]
        pid = f"{meta['model_label']}__r{meta['replicate']:02d}"
        items = form.items if meta["arm"] == "whole_form" else [meta["item"]]
        keys = ([answer_key(k, len(items)) for k in range(1, len(items) + 1)]
                if meta["arm"] == "whole_form" else ["answer"])
        res = by_id.get(req["custom_id"])
        answers, reason = {}, None
        if res is None:
            reason = "no_result"
        elif res["result"]["type"] != "succeeded":
            reason = f"batch_{res['result']['type']}"
        else:
            msg = res["result"]["message"]
            u = msg.get("usage", {})
            usage.append({"model_id": meta["model_id"], "arm": meta["arm"],
                          "input_tokens": u.get("input_tokens", 0),
                          "output_tokens": u.get("output_tokens", 0)})
            if msg.get("stop_reason") == "refusal":
                reason = "refusal"
            elif msg.get("stop_reason") == "max_tokens":
                reason = "truncated"
            else:
                try:
                    answers = json.loads(_answer_text(msg) or "")
                except (json.JSONDecodeError, TypeError):
                    reason = "unparseable"
        for key, item in zip(keys, items):
            raw = answers.get(key) if answers else None
            resp, why = None, reason
            if why is None:
                if raw is None:
                    why = "missing"
                elif raw.strip().lower() == DECLINE:
                    why = "declined"
                elif raw.strip().lower() in form.option_resp[item]:
                    resp = form.option_resp[item][raw.strip().lower()]
                else:
                    why = "not_an_option"
            rows.append({"id": pid, "item": item, "resp": resp,
                         "cov_model": meta["model_id"], "cov_replicate": meta["replicate"],
                         "cov_temperature": 1.0, "cov_effort": meta["effort"] or "",
                         "cov_prompt_version": meta["prompt_version"], "cov_arm": meta["arm"]})
            if why is not None:
                log.append({"id": pid, "item": item, "cov_arm": meta["arm"],
                            "cov_model": meta["model_id"], "reason": why,
                            "raw_answer": raw, "custom_id": req["custom_id"]})
    long = pd.DataFrame(rows)
    long["resp"] = long["resp"].astype("Int64")
    order = {it: i for i, it in enumerate(form.items)}
    long = (long.assign(_o=long["item"].map(order))
                .sort_values(["cov_arm", "id", "_o"]).drop(columns="_o").reset_index(drop=True))
    log = pd.DataFrame(log, columns=["id", "item", "cov_arm", "cov_model", "reason", "raw_answer", "custom_id"])
    log = log.sort_values(["cov_arm", "id", "item"]).reset_index(drop=True)
    usage = (pd.DataFrame(usage).groupby(["model_id", "arm"], as_index=False).sum()
             if usage else pd.DataFrame(columns=["model_id", "arm", "input_tokens", "output_tokens"]))
    return long, log, usage


def qc(long: pd.DataFrame, form: Form, human_resp: set[int]) -> list[str]:
    """Standard long-format checks, per arm. Returns a list of failures (empty = pass)."""
    fails = []
    for col in ("id", "item", "resp"):
        if col not in long:
            fails.append(f"missing column {col}")
    for arm, d in long.groupby("cov_arm"):
        if d["id"].nunique() < 100:
            fails.append(f"{arm}: {d['id'].nunique()} ids < 100")
        if d.duplicated(["id", "item"]).any():
            fails.append(f"{arm}: duplicate id-item rows")
        if set(d["item"]) != set(form.items):
            fails.append(f"{arm}: item set differs from the form")
        bad = set(d["resp"].dropna().astype(int)) - human_resp
        if bad:
            fails.append(f"{arm}: resp values {sorted(bad)} not in the human resp set")
    return fails
