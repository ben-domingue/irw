#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/FWXTC3
# DOI: 10.7910/DVN/FWXTC3 (data)
#   Liu, W. (2026). Dataset for The Correlates Between Achievement Motivation, Gameplay Self-Efficacy, Gameplay
#   Interest, and Learning Progress in Rhythm Learning [Data set]. Harvard Dataverse.
#   https://doi.org/10.7910/DVN/FWXTC3
# License: CC0 1.0 (stated on the record)
# Data: supplementary information files.xls, 136 students, five blocks of 8 items on 1-5. The title names
#   achievement motivation (Am), gameplay self-efficacy (Gse) and gameplay interest (Gi), which ship. Ga and Lv are
#   not explained anywhere in the deposit and are left out.
# Covariates: gender, staff-notation reading, rhythm-game experience, digital game habits, pretest and posttest
#   scores
# Screens: alpha .72-.93; item Am5 runs against the other motivation items and is shipped as stored
# PII: none; respondent ids are row numbers
# Item text: not shipped. The deposit gives codes only.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://dataverse.harvard.edu/api/access/datafile/14524325"
COVS = {"Gender": "cov_gender", "Staff_Notation_Reading_Ability": "cov_reads_staff_notation",
        "Rhythm_Game_Experience": "cov_rhythm_game_experience", "Digital_Game_and_iPad_Habits": "cov_digital_game_habits",
        "Pretest": "cov_pretest", "Posttest": "cov_posttest"}
SCALES = {"achievement_motivation": "Am", "game_self_efficacy": "Gse", "game_interest": "Gi"}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, d, items, lo, hi):
    """d: one row per respondent (and wave), with id and cov_*; items: source columns, or {source column: item}"""
    items = items if isinstance(items, dict) else {c: c for c in items}
    keep = [c for c in ("id", "wave", "treat", "cluster_id") if c in d] + [c for c in d if str(c).startswith("cov_")]
    t = d[keep + list(items)].rename(columns=items).melt(id_vars=keep, var_name="item", value_name="resp")
    t["resp"] = pd.to_numeric(t["resp"])
    t = t.dropna(subset=["resp"])
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any() and t["id"].nunique() >= 100, name
    front = ["id", "item", "resp"] + [c for c in ("wave", "treat", "cluster_id") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    d = pd.read_excel(fetch(URL))
    assert len(d) == 136
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for name, p in SCALES.items():
        ship(f"liu_2026_rhythm_{name}", d, [f"{p}{i}" for i in range(1, 9)], 1, 5)


if __name__ == "__main__":
    main()
