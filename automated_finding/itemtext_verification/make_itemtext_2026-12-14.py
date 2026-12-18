#!/usr/bin/env python3
"""Item text for proano_2026_tax_* and tang_2026_microdrama_* (repos leads 2026-12-14).

Both deposits print code, wording and answer labels side by side, so each item is looked up by its own code.
proano: codebook sheet of the deposit workbook (Spanish). tang: dictionary sheet of the workbook (Chinese wording);
the English is the authors' own, from the readme in the same deposit.
"""
import csv
import re
import sys
from pathlib import Path

import pandas as pd
import requests

AF = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AF.parent / "data"))
import proano_2026_tax_culture as proano  # noqa: E402
import tang_2026_microdrama as tang  # noqa: E402

README = "https://ndownloader.figshare.com/files/71997898"
AGREE7 = {1: ("非常不同意", "Strongly disagree"), 2: ("不同意", "Disagree"), 3: ("有点不同意", "Somewhat disagree"),
          4: ("一般", "Neutral"), 5: ("有点同意", "Somewhat agree"), 6: ("同意", "Agree"), 7: ("非常同意", "Strongly agree")}
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text",
        "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def write(table, rows):
    with open(AF / "itemtext_output" / f"{table}__items.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLS, restval="NA", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(table, len(rows))


def main():
    cb = pd.read_excel(proano.fetch(proano.URL), sheet_name="Libro de codigos").set_index("Variable")
    for p, name in proano.SCALES.items():
        table, rows = f"proano_2026_tax_{name}", []
        for i in range(1, 5):
            opts = dict(x.split(" = ") for x in cb.loc[f"{p}{i}", "Valores"].split("; "))
            assert list(opts) == list("12345")
            for k, lab in opts.items():
                rows.append(dict(table=table, section_id=f"{table}_1", item=f"{p}{i}", language="Spanish", resp=k,
                                 instrument="Questionnaire on trust in the tax administration and tax culture",
                                 item_text=cb.loc[f"{p}{i}", "Etiqueta"].strip(), option_text=lab.strip()))
        write(table, rows)

    zh = pd.read_excel(tang.fetch(tang.URL), sheet_name="数据字典").set_index("变量")["题目原文或说明"]
    r = requests.get(README, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    en = {m[1]: re.sub(r"\s+", " ", m[2]).strip()
          for m in re.finditer(r"- ([A-Z]+\d)\s*: (.*?)(?=\n\s*- |\n\s*\n)", r.content.decode("utf-8").replace("\r", ""),
                               re.S)}
    for p, (name, n) in tang.SCALES.items():
        table, rows = f"tang_2026_microdrama_{name}", []
        for i in range(1, n + 1):
            for k, (o, oe) in AGREE7.items():
                rows.append(dict(table=table, section_id=f"{table}_1", item=f"{p}{i}", language="Chinese", resp=k,
                                 instrument="Post-viewing questionnaire on AI-remade micro-dramas",
                                 item_text=zh[f"{p}{i}"].strip(), item_text_translated=en[f"{p}{i}"],
                                 option_text=o, option_text_translated=oe))
        write(table, rows)


if __name__ == "__main__":
    main()
