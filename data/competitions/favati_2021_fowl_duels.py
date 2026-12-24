"""Duels between male domestic fowl, 2013-2015.

Source: Favati, A., Lovlie, H. & Leimar, O., Dryad doi:10.5061/dryad.n2z34tmtn, read from its Zenodo
mirror, record 3975143, CC0 1.0 (Zenodo API, checked 2026-12-24), file DuelData.tsv. Paper: the same
authors (2021), "Effects of social experience, aggressiveness and comb size on contest success in
male domestic fowl", Royal Society Open Science 8(2), doi:10.1098/rsos.201213.

One row is one staged duel between a focal male and an opponent male. agent_a = the focal male,
agent_b = the opponent. winner = "draw" where the source says so; no scores.

Columns beyond the standard: date (Unix seconds, midnight UTC of the day of the duel), season (aut or
spr), treatment (how the focal male was reared: single, group, or in a pair as dom or sub), weight_a,
weight_b (g), comb_a, comb_b (comb length, mm).

Choices:
- 42 of 372 rows have neither opponent nor outcome and are dropped: 330 duels remain.
- Focal and opponent males are separate sets of birds, and the two birds' roles in the study differ,
  so agent_a's share of wins is about who was chosen as opponent; no homefield column.
- The birds form two groups, one per rearing year, that never met.

Usage: python3 favati_2021_fowl_duels.py <dir holding DuelData.tsv> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_csv(Path(raw) / "DuelData.tsv", sep="\t")
    assert len(x) == 372 and (x.Opp.isna() == x.Outcome.isna()).all()
    x = x.dropna(subset=["Opp"])
    df = pd.DataFrame({"agent_a": x.Id, "agent_b": x.Opp,
                       "winner": x.Outcome.map({"won": "agent_a", "lost": "agent_b", "draw": "draw"}),
                       "date": (pd.to_datetime(x.Date) - pd.Timestamp(0)) // pd.Timedelta(seconds=1),
                       "season": x.Season, "treatment": x.Treatment, "weight_a": x.Wei, "weight_b": x.OppWei,
                       "comb_a": x.Com, "comb_b": x.OppCom})
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.iloc[:, :6].notna().all().all() and (df.agent_a != df.agent_b).all()
    print(f"{len(df)} duels, {len(set(df.agent_a) | set(df.agent_b))} birds, {df.winner.value_counts().to_dict()}, "
          f"{x.Date.min()} to {x.Date.max()}, blanks {df.isna().sum().sum()}")
    with open(Path(out) / "favati_2021_fowl_duels.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
