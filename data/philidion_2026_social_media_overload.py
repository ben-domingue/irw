#!/usr/bin/env python3
# Source: https://zenodo.org/records/24653092
# DOI: 10.5281/zenodo.24653092 (data)
#   Philidion, K., Wintha, P., Setiyati, E., & Erin, E. (2026). The Dark Side of Social Media Platforms: How System
#   Overload Drives Social Media Fatigue, Engagement Decrement, and Discontinuance Intention [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: Respondent.csv (semicolon-delimited), 252 social media users in Indonesia, 30 items, 1-5. Construct names from
#   the record description (four overload dimensions, fatigue, interaction engagement decrement, discontinuance).
# Screens: no duplicate rows, no missing cells, no respondent with one value throughout.
# Covariates: none in the deposit. id is the row index.
# PII: none
# Item text: not shipped -- item codes only (IO1, SFO1, ...); the deposit has no questionnaire.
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

URL = "https://zenodo.org/api/records/24653092/files/Respondent.csv/content"
BLOCKS = {"philidion_2026_information_overload": ("IO", 4),
          "philidion_2026_feature_overload": ("SFO", 4),
          "philidion_2026_social_overload": ("SO", 4),
          "philidion_2026_communication_overload": ("CO", 4),
          "philidion_2026_social_media_fatigue": ("SMF", 5),
          "philidion_2026_discontinuance": ("DI", 4),
          "philidion_2026_engagement_decrement": ("IED", 5)}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, t, lo, hi):
    """t: id, item, resp, optional wave/date, cov_*; drops missing, checks range, QCs, writes"""
    t = t.dropna(subset=["resp"]).copy()
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any(), name
    front = [c for c in ("id", "item", "resp", "wave", "date") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    d = pd.read_csv(fetch(URL), sep=";")
    d.columns = [c.strip() for c in d.columns]
    assert len(d) == 252 and not d.duplicated().any()
    want = [f"{p}{i}" for p, n in BLOCKS.values() for i in range(1, n + 1)]
    assert sorted(want) == sorted(d.columns), set(want) ^ set(d.columns)
    d["id"] = range(1, len(d) + 1)
    for name, (p, n) in BLOCKS.items():
        ship(name, d.melt(id_vars="id", value_vars=[f"{p}{i}" for i in range(1, n + 1)],
                          var_name="item", value_name="resp"), 1, 5)


if __name__ == "__main__":
    main()
