"""Comparative judgement of statements about mathematical definitions, Norway: two tables.

Source: Forbregd, T. A. et al. (2021), DataverseNO doi:10.18710/EOZKTR, CC0 1.0 (Dataverse API,
checked 2026-12-24): KEY.CSV, ME.CSV, WM.CSV. Paper: Torkildsen, Forbregd, Reid & Kanwal (2025),
International Journal of Science and Mathematics Education 23, 2157-2180, doi:10.1007/s10763-024-10534-7.

Judges compared pairs drawn from 32 statements of what matters in a mathematical definition. The two
groups answered different questions, so each is its own table:
  forbregd_2021_definitions_mathematicians  57 research mathematicians: "As a researcher in
      mathematics, where your target group is other mathematicians, what is more important about
      mathematical definitions?"
  forbregd_2021_definitions_educators       62 mathematics teacher educators: "For a mathematical
      definition in the context of teaching and learning, what is more important?"

agent_a = the statement chosen, so winner is always "agent_a" (the source has winner and loser
columns and no slot). Agents are the source's codes; statement_a and statement_b give the text.
rater = the source's judge code. No date, no scores. One row of ME.CSV compares a statement with
itself and is dropped. A judge meeting the same pair twice is kept.

Counts: WM.CSV has the 1,780 judgements the paper reports. ME.CSV has 2,073 where the paper and the
deposit's readme say 1,827. The paper also says 51 of the 62 educators made more than 35 judgements,
which is at least 1,836 and is true of the file, so 1,827 cannot be right and the file is used whole.

Usage: python3 forbregd_2021_math_definitions.py <dir holding KEY.csv, ME.csv, WM.csv> <output dir>
"""
import csv
import sys
from pathlib import Path

TABLES = {"WM": ("forbregd_2021_definitions_mathematicians", 1780, 57),
          "ME": ("forbregd_2021_definitions_educators", 2073, 62)}


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main(raw, out):
    key = {r["key"]: r["statement"].strip() for r in read(Path(raw) / "KEY.csv")}
    assert len(key) == 32
    for f, (table, n, judges) in TABLES.items():
        x = read(Path(raw) / f"{f}.csv")
        assert len(x) == n and len({r["judge"] for r in x}) == judges
        rows = [[r["winner"], r["loser"], "agent_a", r["judge"], key[r["winner"]], key[r["loser"]]]
                for r in x if r["winner"] != r["loser"]]
        ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
        assert all(r[0] != r[1] and all(r) for r in rows) and n - len(rows) <= 1
        with open(Path(out) / f"{table}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["agent_a", "agent_b", "winner", "rater", "statement_a", "statement_b"])
            w.writerows(rows)
        print(f"{table}: {len(rows)} judgements, {judges} judges, {n - len(rows)} dropped")


if __name__ == "__main__":
    main(*sys.argv[1:3])
