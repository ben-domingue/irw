"""Aggression and submission between lemurs in 20 wild groups of three species, Madagascar, 2011-2018.

Source: Seex, L. et al., DataverseNL doi:10.34894/OC4V2A, CC0 1.0 (Dataverse API, checked
2026-12-24), file Aggression.xlsx, second sheet, 3,732 interactions. Paper: Seex, Fichtel, Kappeler &
Hemelrijk (2022), Behavioral Ecology and Sociobiology 76, 133, doi:10.1007/s00265-022-03241-2.

One row is one interaction. agent_a = the source's actor, agent_b = the receiver. winner is
"agent_a" where the source marks the interaction decided and "draw" where it marks it undecided (160),
so agent_b never wins: the source writes the animal that receives a spontaneous submission as the actor.
Agents are "species group animal", since three-letter names recur between groups.

Columns beyond the standard: date (Unix seconds, midnight UTC of the day), time (local clock as the
source gives it), species, group, type, intensity (the source's 1-5 code, blank in 1,436 rows).
  type  as = aggression, answered by submission    dis = displacement    os = spontaneous submission
        ao = aggression, answered neutrally (undecided)    aa = aggression answered by aggression (undecided)

Choices:
- 685 dates, all of one group, are text in day.month.year order and are read that way.
- 672 rows repeat an earlier one in every column. They are kept: 648 are in the three ring-tailed groups
  whose times are mostly on the hour or half-hour, where several interactions fall under one time.
- Animals only met others of their own group, so the table is 20 separate groups.
- No scores and no homefield column.

Usage: python3 seex_2022_lemurs.py <dir holding Aggression.xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_excel(Path(raw) / "Aggression.xlsx", sheet_name="Aggression")
    assert len(x) == 3732 and x.Undec.isin([0, 1]).all()
    assert (x.Type.isin(["ao", "aa"]) == (x.Undec == 1)).all()
    text = x.Date.map(lambda v: isinstance(v, str))
    assert text.sum() == 685 and x.Group[text].unique().tolist() == ["YF"]
    day = x.Date.map(lambda v: pd.to_datetime(v, format="%d.%m.%Y") if isinstance(v, str) else pd.Timestamp(v))
    stem = x.Species + " " + x.Group + " "
    df = pd.DataFrame({
        "agent_a": stem + x.Actor, "agent_b": stem + x.Receiver, "winner": x.Undec.map({0: "agent_a", 1: "draw"}),
        "date": (day - pd.Timestamp(0)) // pd.Timedelta(seconds=1), "time": x.Time.map(lambda t: t.strftime("%H:%M")),
        "species": x.Species, "group": x.Group, "type": x.Type, "intensity": x.Intensity.astype("Int64")})
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.drop(columns="intensity").notna().all().all() and (df.agent_a != df.agent_b).all()
    print(f"{len(df)} interactions, {(df.winner == 'draw').sum()} draws, {len(set(df.agent_a) | set(df.agent_b))} lemurs, "
          f"{stem.nunique()} groups, {day.min().date()} to {day.max().date()}, {df.duplicated().sum()} repeats")
    with open(Path(out) / "seex_2022_lemurs.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
