#!/usr/bin/env python3
"""Item text for choi_2026_payment_motives, _conflict_of_interest and _physician_objectivity.

Stems are the SPSS variable labels and options the SPSS value labels, read by column name. choi_2026_physician_trust is
not built: its stems follow the trust scale of Morgan & Hunt (1994), a published instrument.
Usage: make_itemtext_choi_2026.py OUTDIR
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data"))
import choi_2026_physician_payments as choi  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp"]
TABLES = {"choi_2026_payment_motives": ("study 1", choi.ATT),
          "choi_2026_conflict_of_interest": ("supplementary 3", [f"con{i}" for i in range(1, 5)]),
          "choi_2026_physician_objectivity": ("supplementary 3", [f"obj{i}" for i in range(1, 5)])}


def main():
    for table, (study, items) in TABLES.items():
        _, meta = choi.read_sav(choi.URL.format(choi.STUDIES[study][0]))
        with open(Path(sys.argv[1]) / f"{table}__items.csv", "w", newline="") as f:
            w = csv.DictWriter(f, COLS, restval="NA", lineterminator="\n")
            w.writeheader()
            for i in items:
                prompt, stem = meta.column_names_to_labels[i].split(" - ", 1)
                opts = meta.variable_value_labels[i]
                assert sorted(opts) == list(range(1, 8))
                for k, lab in sorted(opts.items()):
                    w.writerow(dict(table=table, section_id=f"{table}_1", item=i, section_prompt=prompt, item_text=stem,
                                    instrument="Patient perceptions of physicians who receive industry payments",
                                    option_text=lab, resp=int(k)))


if __name__ == "__main__":
    main()
