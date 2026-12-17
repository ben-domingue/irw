"""Step 3: raw logs -> data/<table>__llm.csv (IRW long), __refusals.csv, __usage.csv, and QC.

    python3 scripts/03_parse.py psychotools_conspiracist

No API calls; re-running reproduces the same bytes.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from llmresp import config
from llmresp.administer import read_jsonl
from llmresp.forms import Form
from llmresp.parse import parse, qc

table = sys.argv[1]
form = Form(**json.loads((config.DATA / f"{table}__form.json").read_text()))
raw = config.RAW / table
long, log, usage = parse(form, read_jsonl(raw / "requests.jsonl"), read_jsonl(raw / "results.jsonl"))

human = pd.read_csv(config.DATA / f"{table}__human.csv")
fails = qc(long, form, set(human["resp"].dropna().astype(int)))

long.to_csv(config.DATA / f"{table}__llm.csv", index=False)
log.to_csv(config.DATA / f"{table}__refusals.csv", index=False)
dry = pd.read_csv(config.DATA / f"{table}__dryrun.csv")
prices = config.prices().set_index("model_id")
discount = 1.0 if (raw / "direct.json").exists() else 0.5  # batch price is half
dry["usd"] = dry["usd"] / 0.5 * discount  # dry run is priced at batch rates
usage["usd"] = [(r.input_tokens * prices.loc[r.model_id, "input_per_mtok"]
                 + r.output_tokens * prices.loc[r.model_id, "output_per_mtok"]) / 1e6 * discount
                for r in usage.itertuples()]
usage = usage.merge(dry[["model_id", "arm", "usd"]].rename(columns={"usd": "usd_estimate"}), on=["model_id", "arm"])
usage.to_csv(config.DATA / f"{table}__usage.csv", index=False)

print(f"{len(long)} rows, {long['id'].nunique()} ids, {long['resp'].isna().sum()} NA")
print(log.groupby(["cov_arm", "cov_model", "reason"]).size().to_string() if len(log) else "no NA responses")
print(usage.to_string(index=False))
print(f"billed ${usage['usd'].sum():.2f} vs estimate ${usage['usd_estimate'].sum():.2f}")
print("QC:", "PASS" if not fails else fails)
sys.exit(1 if fails else 0)
