"""Contests between wild eastern chipmunks, 2012-2014.

Source: Couchoux, C. et al. (2020), Dryad doi:10.5061/dryad.1ns1rn8s6, read from its Zenodo mirror,
record 4244538, CC0 1.0 (Zenodo API, checked 2026-12-24), sheet "1. data_contests_chipmunks",
2,297 contests, the number the readme gives. Paper: Couchoux, Garant, Aubert, Clermont & Reale (2021),
Behavioral Ecology 32(2), 277-285, doi:10.1093/beheco/araa127.

One row is one contest between two of 70 chipmunks, won by one of them. agent_a is the animal the
source calls the focal, which it assigned at random, so the order means nothing.

Columns beyond the standard: score_a and score_b (1 for the winner), arrival_a and arrival_b (1 =
first at the spot, 2 = second), initiated_a and initiated_b (1 = the attacker, blank in the 464
contests with no record), sex_*, age_* (juv or ad), site, location, year.

Choices:
- No date: the source gives the year only.
- No homefield column: the source's order is random. Arrival order does matter and has its own columns.
- The animals form four groups that never met; a Bradley-Terry scale covers one group at a time.

Usage: python3 couchoux_2020_chipmunks.py <dir holding the .xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_excel(next(Path(raw).glob("*.xlsx")), sheet_name="1. data_contests_chipmunks")
    ##"outocme" is the source's own spelling
    won, lost = x.contest_outcome_id1, x.contest_outocme_id2
    assert len(x) == 2297 and won.isin([0, 1]).all() and ((won + lost) == 1).all()
    d = {"agent_a": x.id1_focal, "agent_b": x.id2_opponent, "winner": won.map({1: "agent_a", 0: "agent_b"}),
         "score_a": won, "score_b": lost}
    for new, old in (("arrival", "arrival_order"), ("initiated", "initiation_contest"), ("sex", "sex"), ("age", "age")):
        for side, i in (("a", 1), ("b", 2)):
            v = x[f"{old}_id{i}"]
            d[f"{new}_{side}"] = v.astype("Int64") if v.dtype.kind in "if" else v
    d.update(site=x.site, location=x.location_contest, year=x.year)
    df = pd.DataFrame(d)
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    must = df.drop(columns=["initiated_a", "initiated_b"])
    assert must.notna().all().all() and (df.agent_a != df.agent_b).all()
    a = won.sum(); b = lost.sum()
    print(f"{len(df)} contests, {len(set(df.agent_a) | set(df.agent_b))} chipmunks, a {a} b {b}, z {(a - b) / len(df) ** .5:.2f}")
    with open(Path(out) / "couchoux_2020_chipmunks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
