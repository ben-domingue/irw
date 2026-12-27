#!/usr/bin/env python3
# Source: Tiokhin & Derex (2019). Competition for novelty reduces information
#   sampling in a research game - a registered report. Royal Society Open Science,
#   6(5), 180934.
# DOI: 10.1098/rsos.180934
# Data: https://osf.io/7vbj9/, "data_hypotheses_1_2.csv"; columns in "Variables.txt"
# License: CC BY 4.0 (OSF project licence; checked 2026-12-26)
#
# A game: each grid has 25 covered tiles, yellow or blue. The player uncovers as many
#   as they like, then guesses the majority colour and moves on to the next grid.
#   tiokhin_2019_tile_sampling: resp = tiles uncovered before the guess (a count).
#     exposure_n = 25, the tiles in a grid.
#   tiokhin_2019_majority_guess: resp = 1 if the guess was right, else 0.
# item = the grid's place in the fixed order. The colours, and the order in which they
#   appear, are the same for every player (paper, section 2.1), so a grid is one item.
# rt = seconds from the start of the grid to the guess.
# cov_competition = 1 if playing against the recorded guesses of an earlier player of the
#   same sex; a right guess then paid only if it was faster, or the other guess was wrong.
# cov_effort = 1 if an arithmetic problem had to be solved to uncover each tile, so
#   rt includes that work.
# The number of grids per player varies: play lasted 20 minutes, or, with competition,
#   the grids that the competitor had finished. Few players reached the late grids.
# Sample: all 269 players in the file. The paper analyses 260, after exclusions.
# Dropped: 268 last grids that the game's end cut off before a guess.
# Not shipped: the arithmetic problems (the paper does not say whether they were the
#   same for every player).
# Item text: none. The items are colour grids.

import os
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "tiokhin_2019"
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://osf.io/download/aqtn5/"


def fetch(url: str, name: str) -> Path:
    """Download a file once and return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    assert t["id"].nunique() >= 100 and t["item"].nunique() >= 3
    assert t["resp"].notna().all() and (t["resp"] >= 0).all()
    t = t.sort_values(keys).reset_index(drop=True)
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def main() -> None:
    d = pd.read_csv(fetch(URL, "data_hypotheses_1_2.csv"))
    key = ["ID_Player", "Guess_Number"]
    same = [c for c in d.columns if c not in key]
    assert (d.groupby(key)[same].nunique() <= 1).all().all()  # rows repeat per tile
    d = d.drop_duplicates(key)
    assert len(d) == 14879 and d["ID_Player"].nunique() == 269

    cut = d["TilesRevealed"].isna()
    assert cut.sum() == 268 and (cut == d["Correct_Guess"].isna()).all()
    last = d.groupby("ID_Player")["Guess_Number"].transform("max")
    assert (d.loc[cut, "Guess_Number"] == last[cut]).all()
    d = d[~cut].copy()
    assert d["TilesRevealed"].between(0, 25).all() and set(d["Correct_Guess"]) == {0, 1}
    # Fixed grids: success differs between grids far more than chance allows.
    p = d[d["Guess_Number"] <= 20].groupby("Guess_Number")["Correct_Guess"].mean()
    assert p.min() < 0.3 and p.max() > 0.95

    d["id"] = d["ID_Player"].rank(method="dense").astype(int)
    d["item"] = "grid_" + d["Guess_Number"].astype(int).astype(str).str.zfill(3)
    d["cov_age"], d["cov_sex"] = d["Age"], d["Sex"]
    d["cov_competition"], d["cov_effort"] = d["Competition"], d["Effort"]
    d["rt"] = d["ElapsedTime_Guess"].round(2)
    covs = ["cov_age", "cov_sex", "cov_competition", "cov_effort"]
    n = d.assign(resp=d["TilesRevealed"].astype(int), exposure_n=25)
    emit("tiokhin_2019_tile_sampling",
         n[["id", "item", "resp", "exposure_n", "rt", *covs]], ["id", "item"])
    c = d.assign(resp=d["Correct_Guess"].astype(int))
    emit("tiokhin_2019_majority_guess", c[["id", "item", "resp", "rt", *covs]], ["id", "item"])


if __name__ == "__main__":
    main()
