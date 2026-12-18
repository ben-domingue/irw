#!/usr/bin/env python3
"""Item text for five jiang_2025_* tables, from Questionaire.docx in Zenodo 17454399 (CC BY 4.0).

The docx ("Appendix A, Research Instrument") numbers 39 statements 1-39 under five construct headings:
metaverse technology (MTE, 1-6), content design (CDE, 7-15), pedagogy design (PDE, 16-24), student
preference (STP, 25-30), intention to use (ITU, 31-39), each split into sub-headings (VR/AR/MR,
Immersive/Gamified/Feedback, ...). The data columns are "<construct> Q<k>" (data/jiang_2025_metaverse_english.py
writes them as <construct>_Q<k>), and the counts per construct match the docx (6, 9, 9, 6, 9). Code
<construct>_Q<k> = the k-th printed statement under that construct heading: block membership is fixed
by the code, order within the block is the printed order (no deposit file ties a number to wording;
see verify_jiang_2025.py). The sub-heading goes in `subscale`.

The data's PEOU and PUS blocks are not in the docx, so jiang_2025_ease_of_use and jiang_2025_usefulness
get no item text. The response anchors (1-5) are not given anywhere in the deposit, so `option_text` is
blank on every row.
"""
import csv
import io
import re
from pathlib import Path

import docx
import pandas as pd
import requests

URL = "https://zenodo.org/api/records/17454399/files/Questionaire.docx/content"
HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent / "itemtext_output"
RESPDIR = HERE.parent / "irw_output"
INSTRUMENT = ("Metaverse-based English learning questionnaire, Jiang (2025), Appendix A research instrument "
              "(Zenodo 10.5281/zenodo.17454399)")
BLOCKS = {"MTE": ("jiang_2025_metaverse_technology", 6), "CDE": ("jiang_2025_content_design", 9),
          "PDE": ("jiang_2025_pedagogy_design", 9), "STP": ("jiang_2025_student_preference", 6),
          "ITU": ("jiang_2025_intention_to_use", 9)}


def main():
    d = docx.Document(io.BytesIO(requests.get(URL, timeout=120, headers={"User-Agent": "irw-pipeline/1.0"}).content))
    lines = []
    for p in d.paragraphs:
        lines += [x.strip() for x in p.text.split("\n") if x.strip()]
    block = sub = None
    stmts = []  # (block, subscale, number, text)
    for ln in lines:
        m = re.match(r"^.*\((MTE|CDE|PDE|STP|ITU)\)$", ln)
        if m:
            block = m.group(1)
            continue
        m = re.match(r"^(\d+)\.\s*(.+)$", ln)
        if m:
            stmts.append((block, sub, int(m.group(1)), m.group(2).strip()))
            continue
        if block:
            sub = ln
    nums = [s[2] for s in stmts]
    assert nums == list(range(1, 40)), nums
    for code, (table, n) in BLOCKS.items():
        mine = [s for s in stmts if s[0] == code]
        assert len(mine) == n, (code, len(mine))
        resp = pd.read_csv(RESPDIR / f"{table}.csv")
        items = [f"{code}_Q{k}" for k in range(1, n + 1)]
        assert sorted(resp["item"].unique()) == sorted(items), table
        rv = sorted(resp["resp"].unique())
        rows = []
        for k, (_, subscale, num, text) in enumerate(mine, start=1):
            for r in rv:
                rows.append({"table": table, "section_id": f"{table}_1", "subscale": subscale,
                             "item": f"{code}_Q{k}", "instrument": INSTRUMENT, "instructions": "",
                             "section_prompt": "", "item_text": text, "correct_response": "",
                             "option_text": "", "resp": r})
        out = OUTDIR / f"{table}__items.csv"
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(rows)
        print(out.name, len(rows), "rows,", n, "items, resp", rv)


if __name__ == "__main__":
    main()
