"""Tournesol: which of two YouTube videos should be recommended more, ten criteria.

Source: the project's public dataset, https://api.tournesol.app/exports/all/ (a zip rebuilt
every week; export of 2026-12-21 used here, tournesol_version 8aa9afc6), file
`comparisons.csv`. Licence: ODC-By 1.0 (README.txt, LICENSE.txt and metadata.json in the
zip). Paper: Hoang et al. (2021), "Tournesol: A quest for a large, secure and trustworthy
database of reliable human judgments", arXiv 2107.07334.

A contributor places a slider between two videos, once for each criterion they choose to
answer. One table per criterion, as for humaine_2025_*, so that a row is one judgement:
tournesol_2026_<criterion>. "largely_recommended" is the main question; the other nine are
optional. The tables share `comparison` (one contributor and pair) and `rater`.

Columns beyond the standard: rater, comparison, rating and rating_max.

Choices:
- agent_a / agent_b are the source's video_a / video_b, named by their YouTube ids.
- `rating` is the source's score, from -rating_max to +rating_max: negative = video_a is
  preferred, positive = video_b. rating_max is 10, or 2 for later comparisons.
- winner is agent_a below 0, agent_b above 0 and draw at 0 ("they find the two videos
  similar"); score_a/score_b are 1/0, 0/1, 0.5/0.5. The strength of the choice is only in
  `rating`. For backfire_risk the source scores resilience to backfiring risks, so the
  winner is the video judged LESS risky.
- `rater` replaces the source's public username with a number; the usernames, the trust
  scores and the scores computed by Tournesol are not taken.
- date is the Monday of the week in which the comparison was first submitted.
- homefield names the slot whose share of the decided comparisons is above one half by
  |z| >= 3, and the column is absent in the other tables. The contributor picks which video goes in which
  slot, so this need not be an effect of position.

Counts are printed by main().

Usage: python3 tournesol_2026.py <dir holding comparisons.csv> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

CRITERIA = ["largely_recommended", "reliability", "pedagogy", "importance", "layman_friendly",
            "entertaining_relaxing", "engaging", "diversity_inclusion", "better_habits", "backfire_risk"]


def main(raw, out):
    x = pd.read_csv(Path(raw) / "comparisons.csv", keep_default_na=False)
    assert set(x.criteria) == set(CRITERIA)
    assert not x.duplicated(["public_username", "video_a", "video_b", "criteria"]).any()
    assert (x.score.abs() <= x.score_max).all()
    x = x.sort_values(["week_date", "public_username", "video_a", "video_b"], kind="stable")
    x["rater"] = pd.factorize(x.public_username)[0] + 1
    x["comparison"] = x.groupby(["rater", "video_a", "video_b"], sort=False).ngroup() + 1
    x["date"] = pd.to_datetime(x.week_date, format="%Y-%m-%d").astype("datetime64[s]").astype("int64")
    for c in CRITERIA:
        d = x[x.criteria == c]
        sign = (d.score < 0).astype(int) - (d.score > 0).astype(int)
        df = pd.DataFrame({"agent_a": d.video_a, "agent_b": d.video_b,
                           "winner": sign.map({1: "agent_a", -1: "agent_b", 0: "draw"}), "date": d.date,
                           "score_a": sign.map({1: 1, -1: 0, 0: 0.5}), "score_b": sign.map({1: 0, -1: 1, 0: 0.5}),
                           "rater": d.rater, "comparison": d.comparison, "rating": d.score, "rating_max": d.score_max})
        a, b = (sign == 1).sum(), (sign == -1).sum()
        z = (a - b) / (a + b) ** .5
        if abs(z) >= 3:
            df.insert(4, "homefield", "agent_a" if z > 0 else "agent_b")
        print(f"tournesol_2026_{c}: {len(df)} rows, {len(set(df.agent_a) | set(df.agent_b))} videos, "
              f"{df.rater.nunique()} raters, a {a} b {b} draw {len(df) - a - b}, z {z:.2f}")
        ## the family has no validator, so the structure is asserted here and the file is
        ## written with csv, as in madrid_jdm.py
        assert (df["agent_a"] != df["agent_b"]).all() and (df["agent_a"].str.len() == 11).all()
        assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
        assert (df["score_a"] + df["score_b"] == 1).all() and not df["comparison"].duplicated().any()
        with open(Path(out) / f"tournesol_2026_{c}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(df.columns)
            w.writerows(df.astype(object).itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
