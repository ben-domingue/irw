"""Does Qwen on Wiro see the system message? Test proposed by Ben Domingue on irw#1715, 26 December 2026.

40 requests, 10 per cell: a code word stands in the system message or in the user message, with or
without the answer format (json_schema), and the model is asked for it. The same ten words are used in
all four cells, so the token counts can be compared.

Usage (from oneoff/llm-respondents/):
    python -m prompt_arms.wiro_codeword          # shows one request per cell, sends nothing
    python -m prompt_arms.wiro_codeword --run    # PAID: 40 requests, well under a cent (WIRO_API_KEY, WIRO_API_SECRET)
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np
import pandas as pd

from .design import OUT_DIR, RAW_DIR, load_models
from .runner import TRANSIENT_STATUS_CODES, WIRO_URL

LABEL = "qwen4_35b"
SEED = 20261227
WORDS = ("MAPLE", "ANCHOR", "VIOLET", "COPPER", "LANTERN", "HARBOR", "PEPPER", "SADDLE", "WINTER", "BUTTON")
SYSTEM = "You are answering a short question."
QUESTION = "What is the code word? Answer with the code word only. If you were not given one, answer NONE."
FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "resp",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
            "additionalProperties": False,
        },
    },
}


def requests() -> list[dict]:
    """The 40 requests in random order; everything but the place of the word and the format is fixed."""
    model = next(m for m in load_models() if m.label == LABEL)
    out = []
    for i, name in enumerate(WORDS):
        word = f"{name}-{4100 + 37 * i}"
        told = f"The code word is {word}."
        for place in ("system", "user"):
            for fmt in (True, False):
                body = {
                    "model": model.model_id,
                    "messages": [
                        {"role": "system", "content": f"{SYSTEM} {told}" if place == "system" else SYSTEM},
                        {"role": "user", "content": f"{told}\n\n{QUESTION}" if place == "user" else QUESTION},
                    ],
                    "max_tokens": model.max_tokens,
                }
                if fmt:
                    body["response_format"] = FORMAT
                out.append({"word": word, "place": place, "answer_format": fmt, "body": body})
    return [out[k] for k in np.random.default_rng(SEED).permutation(len(out))]


def send(client: httpx.Client, headers: dict, req: dict) -> dict:
    tries = []
    for wait in (2, 5, 10, 20, 0):
        resp = client.post(WIRO_URL, headers=headers, json=req["body"])
        tries.append({"status": resp.status_code, "text": resp.text if resp.status_code == 200 else resp.text[:200]})
        if resp.status_code not in TRANSIENT_STATUS_CODES:
            break
        time.sleep(wait)
    return {**req, "tries": tries}


def table(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        data = json.loads(r["tries"][-1]["text"]) if r["tries"][-1]["status"] == 200 else {}
        usage, choice = data.get("usage") or {}, (data.get("choices") or [{}])[0]
        reply = ((choice.get("message") or {}).get("content") or "").strip()
        rows.append(
            {
                "place": r["place"],
                "answer_format": r["answer_format"],
                "word": r["word"],
                "found": r["word"] in reply,
                "reply": reply,
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "finish_reason": choice.get("finish_reason"),
                "cost_usd": usage.get("cost"),
                "tries": len(r["tries"]),
            }
        )
    return pd.DataFrame(rows).sort_values(["place", "answer_format", "word"], ignore_index=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Code word test for Qwen on Wiro. Without --run: a dry run.")
    ap.add_argument("--run", action="store_true", help="make the 40 PAID calls")
    reqs = requests()
    if not ap.parse_args(argv).run:
        for place, fmt in (("system", True), ("system", False), ("user", True), ("user", False)):
            one = next(r for r in reqs if (r["place"], r["answer_format"]) == (place, fmt))
            print(f"\n== word in the {place} message, answer format {'on' if fmt else 'off'} (10 requests)")
            print(json.dumps(one["body"], indent=1))
        return
    headers = {"Authorization": f"Bearer {os.environ['WIRO_API_KEY'].strip()}:{os.environ['WIRO_API_SECRET'].strip()}"}
    with httpx.Client(timeout=120.0) as client, ThreadPoolExecutor(5) as pool:
        records = list(pool.map(lambda r: send(client, headers, r), reqs))
    raw = RAW_DIR / "reruns" / "wiro_codeword.jsonl"  # requests and replies, never the headers
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    df = table(records)
    df.to_csv(OUT_DIR / "wiro_codeword.csv", index=False)
    print(df.groupby(["place", "answer_format", "prompt_tokens"])["found"].agg(["sum", "size"]).to_string())
    print(f"cost: ${df['cost_usd'].sum():.6f}")


if __name__ == "__main__":
    main()
