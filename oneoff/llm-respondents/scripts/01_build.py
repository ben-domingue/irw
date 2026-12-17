"""Step 1: form, prompts, human data and a priced dry run for one suite table.

    python3 scripts/01_build.py psychotools_conspiracist

Reads IRW at the suite row's irw_version. Writes data/<table>__form.json,
data/<table>__human.csv, prompts/<table>/*.txt, raw/<table>/requests.jsonl and
data/<table>__dryrun.csv. Spends nothing: count_tokens is free.
"""
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import irw
import pandas as pd

from llmresp import administer, config
from llmresp.forms import SYSTEM_PROMPT, build_form, render_item_alone, render_whole_form

table = sys.argv[1]
row = config.row(table)

# Rights gate: the instrument family must be `ship` in the register.
reg = pd.read_csv(config.REGISTER)
verdict = reg.loc[reg["family"] == row["rights_family"], "verdict"].unique()
if list(verdict) != ["ship"]:
    raise SystemExit(f"{table}: rights family {row['rights_family']!r} verdict {list(verdict)}; must be ship")

pinned = irw.use_version(int(row["irw_version"]), quiet=True)
assert pinned.attrs["irw_version"] == int(row["irw_version"])
it = irw.itemtext(table)
if isinstance(it, str):
    raise SystemExit(it)
form = build_form(it, row)
if row["resp_type"] == "binary" and "correct_response" not in it:
    raise SystemExit(f"{table}: binary table without correct_response")

config.DATA.mkdir(exist_ok=True)
(config.DATA / f"{table}__form.json").write_text(json.dumps(asdict(form), indent=1))

human = irw.fetch(table)
human = human[["id", "item", "resp"]].copy()
human["item"] = human["item"].astype(str)
if set(human["item"]) != set(form.items):
    raise SystemExit(f"{table}: human items {sorted(set(human['item']) ^ set(form.items))} differ from item text")
human.sort_values(["id", "item"]).to_csv(config.DATA / f"{table}__human.csv", index=False)

# Previews to read by eye before spending anything.
pdir = config.PROMPTS / table
pdir.mkdir(parents=True, exist_ok=True)
u, s = render_whole_form(form)
(pdir / "whole_form.txt").write_text(f"[system]\n{SYSTEM_PROMPT}\n\n[user]\n{u}\n\n[schema]\n{json.dumps(s, indent=1)}\n")
u, s = render_item_alone(form, form.items[0])
(pdir / "item_alone_example.txt").write_text(f"[system]\n{SYSTEM_PROMPT}\n\n[user]\n{u}\n\n[schema]\n{json.dumps(s, indent=1)}\n")

models = config.models()
reqs = administer.build_requests(form, models, row["arms"].split(";"))
raw = config.RAW / table
if (raw / "batch.json").exists():
    raise SystemExit(f"{raw}/batch.json exists: already submitted, not rebuilding requests")
administer.write_requests(reqs, raw / "requests.jsonl")

cost = administer.dry_run(administer.client(), reqs, models, config.prices())
cost.to_csv(config.DATA / f"{table}__dryrun.csv", index=False)
print(f"{table} at IRW v{row['irw_version']}: {len(form.items)} items, {human['id'].nunique()} humans, {len(reqs)} requests")
print(cost.to_string(index=False))
print(f"TOTAL estimated (batch price): ${cost['usd'].sum():.2f}")
