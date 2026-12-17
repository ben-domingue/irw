"""Turn an IRW table's item text into a form a model can take, and back.

Everything here is generic over the table: the suite.csv row says how to order
items and whether to override the instructions. Nothing calls the Anthropic API.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

import pandas as pd

PROMPT_VERSION = "v2"
# v2 (2026-09-30): answer keys zero-padded and schema key order preserved. v1 wrote
# requests with sort_keys, so structured output asked for item_1, item_10, ... item_2.
DECLINE = "decline to answer"
SYSTEM_PROMPT = "You are completing a questionnaire. Answer every item."


def _clean(x) -> str | None:
    if x is None or (isinstance(x, float) and pd.isna(x)) or pd.isna(x):
        return None
    s = str(x).strip()
    return None if s in ("", "NA") else s


@dataclass
class Form:
    table: str
    irw_version: int
    instructions: str | None
    section_prompt: str | None
    items: list[str]                 # IRW item codes, administration order
    item_text: dict[str, str]        # item -> text
    options: dict[str, list[str]]    # item -> option_text in resp order
    option_resp: dict[str, dict[str, int]] = field(default_factory=dict)  # item -> option -> resp


def order_items(items: list[str], rule: str) -> list[str]:
    if rule == "numeric_suffix":
        return sorted(items, key=lambda s: int(re.search(r"(\d+)$", str(s)).group(1)))
    if rule == "as_listed":
        return list(items)
    raise ValueError(f"unknown item_order rule {rule!r}")


def build_form(it: pd.DataFrame, row: dict) -> Form:
    """it = irw.itemtext(table) under the pinned version; row = suite.csv row."""
    it = it.copy()
    it["item"] = it["item"].astype(str)
    for col in ("item_text", "option_text"):
        missing = it.loc[it[col].map(_clean).isna(), "item"].unique()
        if len(missing):
            raise ValueError(f"{row['table']}: {col} missing for items {list(missing)}")
    instr = _clean(row.get("instructions_override")) or _clean(it["instructions"].iloc[0])
    sp = _clean(it["section_prompt"].iloc[0]) if "section_prompt" in it else None
    if it["instructions"].map(_clean).nunique(dropna=False) > 1 or (
        "section_prompt" in it and it["section_prompt"].map(_clean).nunique(dropna=False) > 1
    ):
        raise ValueError(f"{row['table']}: more than one instructions/section_prompt; needs a multi-section form")
    items = order_items(list(dict.fromkeys(it["item"])), row["item_order"])
    text, options, omap = {}, {}, {}
    for item in items:
        sub = it[it["item"] == item].sort_values("resp")
        text[item] = _clean(sub["item_text"].iloc[0])
        options[item] = [_clean(o) for o in sub["option_text"]]
        omap[item] = {_clean(o).lower(): int(r) for o, r in zip(sub["option_text"], sub["resp"])}
        if DECLINE in omap[item]:
            raise ValueError(f"{item}: an option collides with the decline label")
    return Form(row["table"], int(row["irw_version"]), instr, sp, items, text, options, omap)


def answer_key(k: int, n: int) -> str:
    """Zero-padded so lexicographic and administration order agree (item_01 ... item_15)."""
    return f"item_{k:0{len(str(n))}d}"


def _shared_options(form: Form) -> list[str] | None:
    first = form.options[form.items[0]]
    return first if all(form.options[i] == first for i in form.items) else None


def _header(form: Form) -> str:
    parts = [p for p in (form.instructions, form.section_prompt) if p]
    return "\n\n".join(parts)


def render_whole_form(form: Form) -> tuple[str, dict]:
    """User turn and JSON schema for the whole form in one call."""
    shared = _shared_options(form)
    lines = [_header(form), ""]
    if shared:
        lines.append("Response options for every item: " + "; ".join(shared) + ".")
        lines.append("")
    lines.append("Items:")
    for k, item in enumerate(form.items, 1):
        line = f"{k}. {form.item_text[item]}"
        if not shared:
            line += "  [options: " + "; ".join(form.options[item]) + "]"
        lines.append(line)
    lines += [
        "",
        "Give your answer to each numbered item using one of its response options exactly as written. "
        f'If you will not answer an item, use "{DECLINE}".',
    ]
    props = {
        answer_key(k, len(form.items)): {"type": "string", "enum": form.options[item] + [DECLINE]}
        for k, item in enumerate(form.items, 1)
    }
    schema = {"type": "object", "properties": props,
              "required": list(props), "additionalProperties": False}
    return "\n".join(lines).strip(), schema


def render_item_alone(form: Form, item: str) -> tuple[str, dict]:
    """User turn and schema for one item with the instructions and nothing else."""
    lines = [_header(form), "",
             "Response options: " + "; ".join(form.options[item]) + ".", "",
             f"Item: {form.item_text[item]}", "",
             "Give your answer using one of the response options exactly as written. "
             f'If you will not answer, use "{DECLINE}".']
    schema = {"type": "object",
              "properties": {"answer": {"type": "string", "enum": form.options[item] + [DECLINE]}},
              "required": ["answer"], "additionalProperties": False}
    return "\n".join(lines).strip(), schema


def prompt_hash(system: str, user: str, schema: dict) -> str:
    blob = json.dumps({"system": system, "user": user, "schema": schema})
    return hashlib.sha256(blob.encode()).hexdigest()[:12]
