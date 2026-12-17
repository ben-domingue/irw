"""Step 5: inline page data + findings into report_template.html -> report.html.

    python3 scripts/05_report.py psychotools_conspiracist

Prose that depends on the results is hand-written in data/<table>__findings.json
(keys: short, refusals, caveats; HTML allowed). Everything numeric comes from
04's page_data.json, 03's refusal log and usage, and 01's prompt preview.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from llmresp import config

table = sys.argv[1]
d = json.loads((config.DATA / f"{table}__page_data.json").read_text())
fnd = json.loads((config.DATA / f"{table}__findings.json").read_text())
log = pd.read_csv(config.DATA / f"{table}__refusals.csv")
usage = pd.read_csv(config.DATA / f"{table}__usage.csv")
prompt = (config.PROMPTS / table / "whole_form.txt").read_text().split("[schema]")[0].strip()
M = d["meta"]
models = pd.DataFrame(M["models"])
label = dict(zip(models["model_id"], models["label"]))
names = {"haiku45": "Claude Haiku 4.5", "sonnet55": "Claude Sonnet 5.5", "opus55": "Claude Opus 5.5"}

def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


summ = pd.DataFrame(d["summary"])
wf = summ[summ["arm"] == "whole_form"].set_index("model")
kv = [(f"{M['n_humans']:,}", "people in the human sample"),
      (f"{int(models['replicates'].sum())}", "model runs per arm (3 models × 40)"),
      (str(len(M["items"])), "items, five response options")]
for lab in models["label"]:
    if lab in wf.index:
        kv.append((ordinal(round(100 * wf.loc[lab, "pct_of_mean"])), f"{names[lab].replace('Claude ', '')}: human percentile of its mean (whole form)"))

na = (log.assign(model=log["cov_model"].map(label)).groupby(["model", "cov_arm", "reason"]).size()
         .reset_index(name="n").rename(columns={"cov_arm": "arm"}))
na = na.sort_values(["arm", "model", "reason"])

fields = {
    "date": M["date"], "ver": M["irw_version"], "nh": f"{M['n_humans']:,}", "prompt": prompt, "kv": kv,
    "na_table": na.to_dict("records"),
    "models": ", ".join(f"{names[l]} (<code>{m}</code>)" for l, m in zip(models["label"], models["model_id"])),
    "dataref": fnd.get("dataref", ""),
    "template": (
        "<p><strong>Adding a table is one row in <code>suite.csv</code>.</strong> That row names the IRW version to pin, the "
        "instrument's rights family (the build stops unless the IRW rights register says <em>ship</em>), whether answers are "
        "Likert or right/wrong, how to order the items, and which arms to run. <code>models.csv</code> lists the examinees.</p>"
        "<ol><li><code>01_build.py</code> builds the form from <code>irw.itemtext()</code>, saves the human data, writes prompt "
        "previews to read, and prices a dry run. It spends nothing.</li>"
        "<li><code>02_administer.py --go</code> submits one Message Batch and saves every raw response.</li>"
        "<li><code>03_parse.py</code> turns the raw responses into an IRW long table (<code>id, item, resp, cov_*</code>) with a "
        "log of every missing answer. It runs the standard checks and never calls the API.</li>"
        "<li><code>04_analyse.R</code> calibrates on humans and scores the model runs. <code>05_report.py</code> builds this page.</li></ol>"),
    "repro": (f"Data: IRW v{M['irw_version']} (item text and responses pinned). GRM fit with mirt {M['mirt']}, EAP scoring. "
              f"API cost at batch prices: ${usage['usd'].sum():.2f} (dry-run estimate ${usage['usd_estimate'].sum():.2f}). "
              "Code and raw request/response logs: <code>oneoff/llm-respondents/</code> in the IRW working tree. "
              "Nothing here has been uploaded to the IRW."),
}
fields.update({k: fnd[k] for k in ("short", "refusals", "caveats") if k in fnd})

page = (config.ROOT / "report_template.html").read_text()
page = page.replace("__DATA__", json.dumps(d, separators=(",", ":"))).replace("__FINDINGS__", json.dumps(fields))
(config.ROOT / "report.html").write_text(page)
print(f"wrote report.html ({len(page) / 1024:.0f} KB)")
