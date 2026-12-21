#!/usr/bin/env python3
"""Item text for wunderlich_2024_cafqa (automated_finding Step 3.5, built after the response table
was final).

    python3 make_itemtext_wunderlich_2024_cafqa.py <zenodo_record_8296934.json>

The argument is the record's own JSON as served by https://zenodo.org/api/records/8296934 (version
2.0.0, CC BY-NC 4.0). Its description holds a two-column table, "Variable Name" beside "CAFQa Item":
the variable names are the data files' column names and the IRW item codes
(data/wunderlich_2024_cafqa.py keeps them), so text is tied to code BY NAME, with no order inference.

Language. The CAFQa was developed and administered in German (Wunderlich et al. 2023, Sci Rep,
10.1038/s41598-023-40290-7: "we developed the questionnaire in German. For this article, we translated
all items into English using DeepL and had them proofread by a native English speaker"). The deposit's
four CSVs and its description carry no German wording, so the authors' English ships in the base fields
as the fallback: language=German, *_translated empty, text_source=translated_substitute.

Anchors. The description gives the scoring: -2 "I do not agree at all", -1 "I do not agree",
0 "I agree in part", 1 "I agree", 2 "I very much agree". Four items carry a superscript "a" in the
description; the paper (10.2196/57658, Table 1 footnote, and "The alarm coping scale consists of items
that are reversely scored") says these are reverse scored, and the deposited files hold the reversed
scores (Table 1's item means match the files). So for those four the option rows run the other way:
resp 2 is "I do not agree at all". The same marker gives the subscale: marked = Alarm coping, unmarked =
Alarm stress.
"""
import csv
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent          # automated_finding/
TABLE = "wunderlich_2024_cafqa"
COLS = ["table", "section_id", "subscale", "item", "instrument", "language", "instructions", "section_prompt",
        "item_text", "correct_response", "option_text", "resp", "instructions_translated",
        "section_prompt_translated", "item_text_translated", "option_text_translated"]
LABELS = {-2: "I do not agree at all", -1: "I do not agree", 0: "I agree in part", 1: "I agree",
          2: "I very much agree"}
REVERSED = {"procedural_instruction", "respond_quickly", "ward_floor", "alarm_limits"}


def main(record_json):
    desc = json.loads(Path(record_json).read_text(encoding="utf-8"))["metadata"]["description"]
    for k, v in LABELS.items():       # the description states each score beside its label
        assert f"{k}/" in html.unescape(desc) and v in html.unescape(desc), (k, v)
    block = desc[desc.index("CAFQa Item"):desc.index("Other variables in the data set")]
    rows = re.findall(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", block, re.S)
    stems, marked = {}, set()
    for code, cell in rows:
        code = code.strip()
        if "<sup>a</sup>" in cell:
            marked.add(code)
        stems[code] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<sup>a</sup>|<[^>]+>", "", cell))).strip()
    assert marked == REVERSED, marked

    resp = pd.read_csv(HERE / "irw_output" / f"{TABLE}.csv", usecols=["item", "resp"])
    assert set(stems) == set(resp["item"]), set(stems) ^ set(resp["item"])
    levels = sorted(resp["resp"].unique().tolist())
    assert levels == sorted(LABELS), levels
    out = []
    for code, text in stems.items():
        for k in levels:
            out.append({"table": TABLE, "section_id": f"{TABLE}_1",
                        "subscale": "Alarm coping" if code in REVERSED else "Alarm stress",
                        "item": code,
                        "instrument": "Charité Alarm Fatigue Questionnaire (CAFQa), Wunderlich et al. 2023",
                        "language": "German", "instructions": "", "section_prompt": "", "item_text": text,
                        "correct_response": "",
                        "option_text": LABELS[-k] if code in REVERSED else LABELS[k], "resp": k,
                        "instructions_translated": "", "section_prompt_translated": "",
                        "item_text_translated": "", "option_text_translated": ""})
    p = HERE / "itemtext_output" / f"{TABLE}__items.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(out)
    print(f"{p.name}: {len(out)} rows, {len(stems)} items")
    for code, text in stems.items():
        print(f"  {code}{' [R]' if code in REVERSED else ''}: {text}")


if __name__ == "__main__":
    main(sys.argv[1])
