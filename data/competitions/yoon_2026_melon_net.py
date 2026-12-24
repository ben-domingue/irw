"""Which of two netted melons has the better net: pairwise judgements by three trained assessors.

Source: https://doi.org/10.5281/zenodo.24270470, `melon_net_ranking_data.zip`, folder
data/judgments. Licence: CC BY 4.0 (the record, and LICENSE-CC-BY-4.0.txt in the zip).
Yoon, S. & Ahn, T. I. (2026), "Data, code, apps and model weights for 'A human-referenced
AI model for ranking netted melons by perceived net quality from trained assessors'
pairwise judgments'".

On screen: "Which has the better net quality?", judged on the net only. "No clear
difference" was allowed. Three tables, one per file and kind of picture:

  yoon_2026_melon_net_real       real_fruit_judgments.csv, photos of 270 fruits, 9 cultivars
  yoon_2026_melon_net_external   external_set_judgments.csv, fruits from other settings and batches
  yoon_2026_melon_net_synthetic  controlled_synthetic_judgments.csv, rendered or AI-generated melons

Columns beyond the standard: rater, pair, kind, session, trial, decision_ms, and collection
(real), set (external) or render and factor (synthetic), all as the source gives them.

Choices:
- The contestants are the pictures, by the source's keys: <CULTIVAR>_<fruit>_<view> for the
  real fruits, so one fruit has several contestants.
- Real and synthetic: agent_a is the picture on the left and agent_b the one on the right.
  External: agent_a is the source's item_a; the file does not give the screen side.
- Every assessor judged each real and synthetic pair twice, in two sessions, with the sides
  swapped; both are kept.
- winner is draw for "no clear difference"; score_a/score_b are 1/0, 0/1, 0.5/0.5.
- homefield is "agent_a" in the synthetic table only: the left picture wins more often, |z| >= 3
  (printed by main()), with the sides balanced by design.
- rater is the source's assessor number, 1 to 3, the same person in all three tables.
- No date: the source gives none.

Usage: python3 yoon_2026_melon_net.py <dir holding the three files> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

TABLES = {
    "real": ("real_fruit_judgments.csv", 5040, "image_left", "image_right", "choice", ["collection"]),
    "external": ("external_set_judgments.csv", 5106, "item_a", "item_b", "outcome_note", ["set"]),
    "synthetic": ("controlled_synthetic_judgments.csv", 5616, "stimulus_left", "stimulus_right", "choice",
                  ["render", "factor"])}
OUTCOME = {"left": ("agent_a", 1, 0), "right": ("agent_b", 0, 1), "no clear difference": ("draw", 0.5, 0.5),
           "item_a preferred": ("agent_a", 1, 0), "item_b preferred": ("agent_b", 0, 1)}


def main(raw, out):
    for short, (name, n, left, right, outcome, extra) in TABLES.items():
        d = pd.read_csv(Path(raw) / name, keep_default_na=False)
        assert len(d) == n and set(d[outcome]) <= set(OUTCOME)
        o = d[outcome].map(OUTCOME)
        df = pd.DataFrame({"agent_a": d[left], "agent_b": d[right], "winner": o.str[0], "score_a": o.str[1],
                           "score_b": o.str[2], "rater": d.assessor.str.removeprefix("Assessor ").astype(int),
                           "pair": d.pair_id, "kind": d.kind, "session": d.session, "trial": d.order_in_session,
                           "decision_ms": d.decision_time_ms, **{c: d[c] for c in extra}})
        a, b = (df.winner == "agent_a").sum(), (df.winner == "agent_b").sum()
        z = (a - b) / (a + b) ** .5
        if abs(z) >= 3:
            df.insert(3, "homefield", "agent_a" if z > 0 else "agent_b")
        print(f"yoon_2026_melon_net_{short}: {len(df)} rows, {len(set(df.agent_a) | set(df.agent_b))} pictures, "
              f"a {a} b {b} draw {len(df) - a - b}, z {z:.2f}")
        ## the family has no validator, so the structure is asserted here and the file is
        ## written with csv, as in madrid_jdm.py
        assert (df["agent_a"] != df["agent_b"]).all() and (df["agent_a"].str.len() > 0).all()
        assert (df["score_a"] + df["score_b"] == 1).all() and set(df["rater"]) == {1, 2, 3}
        assert not df.duplicated(["rater", "pair", "session"] + (["render"] if short == "synthetic" else [])
                                 + (["collection"] if short == "real" else [])).any()
        with open(Path(out) / f"yoon_2026_melon_net_{short}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(df.columns)
            w.writerows(df.astype(object).itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
