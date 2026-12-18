#!/usr/bin/env python3
"""Item text for callista_2026_* (repos sweep 2026-12-14, automated_finding Step 3.5).

    python3 make_itemtext_repos_2026-12-14.py

The text is ITEM_STEMS in data/callista_2026_proxy_buying.py: the code -> header map that script uses to
name the items, asserted there against the deposit's own column headers (Zenodo 10.5281/zenodo.21723777).
Reading it from the build script is what keeps one derivation, not two. Response options carry no labels
in the deposit, so option_text is blank. Items and resp sets are asserted equal to the staged tables.
"""
import csv
import importlib.util
from pathlib import Path

import pandas as pd

AF = Path(__file__).resolve().parent.parent
COLS = ["table", "section_id", "item", "instrument", "instructions", "section_prompt", "item_text",
        "correct_response", "option_text", "resp"]
spec = importlib.util.spec_from_file_location("build", AF.parent / "data" / "callista_2026_proxy_buying.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
out = AF / "itemtext_output"
out.mkdir(parents=True, exist_ok=True)
for table, items in build.BLOCKS.items():
    resp = pd.read_csv(AF / "irw_output" / f"{table}.csv", usecols=["item", "resp"])
    assert set(resp["item"]) == set(items), table
    with open(out / f"{table}__items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        for item in items:
            for k in sorted(resp["resp"].unique()):
                w.writerow({"table": table, "section_id": f"{table}_1", "item": item, "resp": k,
                            "instrument": "Cross-border proxy buying questionnaire (Callista & Tjhiputra 2026)",
                            "instructions": "", "section_prompt": "", "item_text": build.ITEM_STEMS[item].strip(),
                            "correct_response": "", "option_text": ""})
    print(table, len(items))
