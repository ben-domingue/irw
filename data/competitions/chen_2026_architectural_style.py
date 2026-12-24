"""Forced choice between AI-generated facades in the styles of known architects, 2026.

Source: Chen, Y.-C. (2026), Zenodo doi:10.5281/zenodo.18869657, CC BY 4.0, file
kahoot_raw_data.csv.xlsx (3,392 rows = 106 students x 32 questions). The dataset of "Quantifying Built
Environment Aesthetics: A Generative AI Approach to Decoupling Architectural Style and Form".

Spatial-design students at a university in Taiwan saw two facades at a time and picked the one they
preferred; no answer took more than five seconds. The contestants are eight styles: seven named after
architects or practices, and "Original", which the deposit does not explain. The images were made by a
model and are not the architects' work.

Columns beyond the standard: rater (the source's participant code), question (Test1-Test32), rt
(seconds), rater_year, rater_gender.

Choices:
- agent_a is Stimulus_A, agent_b Stimulus_B; every student saw the 32 questions with the same sides.
- 94 rows have no response (time ran out) and are dropped: 3,298 of 3,392 remain.
- Some pairs of styles appear in more than one question, with different images; `question` tells them apart.
- No homefield column: main() prints the z of agent_a's share, below |3|.
- The students' design-course score is a grade and is left out. No date in the source.

Usage: python3 chen_2026_architectural_style.py <dir holding kahoot.xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_excel(Path(raw) / "kahoot.xlsx")
    assert len(x) == 3392 and not x.duplicated(["Item ID", "Participant"]).any()
    for c in ("Stimulus_A", "Stimulus_B", "Response"):
        x[c] = x[c].str.strip()
    gone = x.Response.isna()
    x = x[~gone]
    first = x.Response == x.Stimulus_A
    assert (first ^ (x.Response == x.Stimulus_B)).all()
    df = pd.DataFrame({
        "agent_a": x.Stimulus_A, "agent_b": x.Stimulus_B, "winner": first.map({True: "agent_a", False: "agent_b"}),
        "score_a": first.astype(int), "score_b": (~first).astype(int), "rater": x.Participant,
        "question": x["Item ID"], "rt": x["Reaction Time"], "rater_year": x["Academic Year"], "rater_gender": x.Gender})
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.notna().all().all() and (df.agent_a != df.agent_b).all()
    a = first.sum(); b = len(df) - a
    print(f"{len(df)} choices ({gone.sum()} time-outs dropped), {len(set(df.agent_a) | set(df.agent_b))} styles, "
          f"{df.rater.nunique()} raters, a {a} b {b}, z {(a - b) / len(df) ** .5:.2f}")
    with open(Path(out) / "chen_2026_architectural_style.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
