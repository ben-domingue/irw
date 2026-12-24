"""Which of two street scenes looks safer to cycle in: EG-PCS paired comparisons.

Source: Perdigao, Costa, Santiago & Marques (2026), EG-PCS Dataset v1.1.0, https://doi.org/10.5281/zenodo.21242459
(CC BY 4.0), `comparisons/comparisons.csv`. Companion paper: "Learning to See Like Humans: Gaze-Aligned Cycling
Safety Prediction", IEEE ITSC 2026.

The source's data dictionary, on `score`: -1 "The participant preferred the left image in that pair", 0 "Tie / no
clear preference: The online participant judged both images as similarly safe", +1 the right image. One row is one
judgement: 13,623, the number in the source's README.

Choices:
- agent_a = the left image, agent_b = the right image, named <subset>/<file name> because file names repeat across
  the subsets. winner = "draw" for a tie. Ties were possible online only; the laboratory survey was forced choice
  (forced_choice = 1).
- No homefield column. In the six city subsets the right image wins 51.0% of the decided pairs (z = 1.9). In `sequences`
  it wins 58.6%, but there the two file names share a stem (one scene, by the look of it) and the higher-numbered one
  is always on the right, so side and image cannot be told apart.
- survey is the source's survey id, numbered in order of appearance (a stray leading space, present on part of the rows
  of one id, is dropped). There are 262, for 251 participants, most with about the 65 trials each participant was
  given: nearly one per person, but the source does not say that they are persons. The source's ids look like the
  time a session began; that is not documented, so there is no date column.
- trial is the source's trial number; it can repeat within a survey.
- The images, gaze maps and eye-tracking recordings are not here. Most images are seen once or twice and
  the comparison graph has 1,648 unconnected parts; the largest holds 4,477 of the 9,790 images.

Usage: python3 perdigao_2026_cycling_safety.py <dir holding comparisons.csv> <output dir>
"""
import collections
import csv
import sys
from pathlib import Path

TABLE = "perdigao_2026_cycling_safety"
WINNER = {"-1": ("agent_a", 1, 0), "0": ("draw", 0.5, 0.5), "1": ("agent_b", 0, 1)}


def main(raw, out):
    src = list(csv.DictReader(open(Path(raw) / "comparisons.csv", encoding="utf-8")))
    survey, rows = {}, []
    for r in src:
        lab = r["has_eyetracker_source"] == "True"
        assert not (lab and r["score"] == "0")
        w, a, b = WINNER[r["score"]]
        rows.append([f"{r['dataset']}/{r['image_l']}", f"{r['dataset']}/{r['image_r']}", w, a, b, r["dataset"],
                     survey.setdefault(r["survey_id"].strip(), len(survey) + 1), r["trial_id"], int(lab)])
    n = collections.Counter(r[2] for r in rows)
    assert n == {"agent_b": 5115, "agent_a": 4683, "draw": 3825} and all(r[0] != r[1] for r in rows)
    assert len({x for r in rows for x in r[:2]}) == 9790
    print(f"{TABLE}: {len(rows)} comparisons, {len(survey)} surveys, {dict(n)}")
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "subset", "survey", "trial",
                    "forced_choice"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
