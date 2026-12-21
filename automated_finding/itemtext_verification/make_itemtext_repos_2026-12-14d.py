#!/usr/bin/env python3
"""Item text for chatzopoulou_2026_mv_practices and _mv_barriers (repos sweep 2026-12-14d, Step 3.5).

    python3 make_itemtext_repos_2026-12-14d.py

Source: codebook.xlsx in Zenodo 10.5281/zenodo.22763861 (CC BY 4.0). Its VARIABLE LABELS column gives, per
variable, "<group heading> [<n>. <text>]"; VALUE LABELS gives "1 Not important , 2 ...". The variable name
is the item code used by data/chatzopoulou_2026_metaverse_civic.py (the build keeps the deposit's codes), so
the tie from code to text is the codebook row itself. The 15 TAM3 construct tables are held (register row
CHATZOPOULOU-2026-TAM3) and not built here. Items and resp sets are asserted equal to the staged tables.
"""
import csv
import importlib.util
import io
import re
from pathlib import Path

import pandas as pd
import requests

AF = Path(__file__).resolve().parent.parent
COLS = ["table", "section_id", "item", "instrument", "instructions", "section_prompt", "item_text",
        "correct_response", "option_text", "resp"]
CODEBOOK = "https://zenodo.org/api/records/22763861/files/codebook.xlsx/content"
INSTRUCTIONS = {"chatzopoulou_2026_mv_practices": "",
                "chatzopoulou_2026_mv_barriers": ""}
spec = importlib.util.spec_from_file_location("build", AF.parent / "data" / "chatzopoulou_2026_metaverse_civic.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
cb = pd.read_excel(io.BytesIO(requests.get(CODEBOOK, timeout=120, headers=build.UA).content))
cb.columns = ["var", "label", "values"]
cb = cb.set_index("var")
out = AF / "itemtext_output"
out.mkdir(parents=True, exist_ok=True)
for table in ["chatzopoulou_2026_mv_practices", "chatzopoulou_2026_mv_barriers"]:
    items = build.BLOCKS[table]
    resp = pd.read_csv(AF / "irw_output" / f"{table}.csv", usecols=["item", "resp"])
    assert set(resp["item"]) == set(items), table
    sections, rows = {}, []
    for item in items:
        lab = " ".join(str(cb.loc[item, "label"]).split())
        m = re.fullmatch(r"([A-E])\. (.+?) \[\d+\. (.+)\]", lab)
        assert m, (item, lab)
        letter, heading, text = m.groups()
        assert item.split("_")[1][0] == letter, (item, letter)
        sid = sections.setdefault(letter, f"{table}_{len(sections) + 1}")
        opts = dict((int(k), v.strip()) for k, v in re.findall(r"(\d) ([^,]+)", str(cb.loc[item, "values"])))
        assert sorted(opts) == [1, 2, 3, 4, 5], (item, opts)
        for k in sorted(opts):
            rows.append({"table": table, "section_id": sid, "item": item, "resp": k,
                         "instrument": "Metaverse-enabled civic participation survey (Chatzopoulou, Tsoutsa & Fitsilis 2026)",
                         "instructions": INSTRUCTIONS[table], "section_prompt": f"{letter}. {heading}",
                         "item_text": text.strip(), "correct_response": "", "option_text": opts[k]})
    assert set(r["resp"] for r in rows) >= set(resp["resp"])
    with open(out / f"{table}__items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    print(table, len(items), len(rows))
