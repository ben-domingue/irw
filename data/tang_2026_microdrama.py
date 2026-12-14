#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35148403
# DOI: 10.6084/m9.figshare.35148403 (data)
#   Tang, C., & Wang, S. (2026). Does Knowing Change Believing? Truthful Source Statements and Character
#   Authenticity in AI-Remade Micro-Drama Scenes [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35148403
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: N832.xlsx, sheet "Analysis Data"; the Chinese dictionary is in the same workbook and the English one in
#   "english data dictionary and repository readme.txt". Seven multi-item scales, 1 = strongly disagree to 7 =
#   strongly agree, none reverse-scored.
# Design: two crossed factors, so no treat column: cov_production_mode and cov_source_statement, plus cov_story
# Not carried: TF1 and TI1 (single items), platform tick-boxes, screening columns with one value
# Sample: the authors removed 16 respondents who failed the attention check
# Screens: alpha .84-.87; no straightlined respondent
# PII: none; respondent ids are row numbers
# Item text: shipped (Chinese wording from the workbook's dictionary sheet, English from the authors' readme)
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

URL = "https://ndownloader.figshare.com/files/71997895"
LABELS = {
    "ProductionMode": ("cov_production_mode", {0: "human-filmed", 1: "AI remake"}),
    "Disclosure": ("cov_source_statement", {0: "none", 1: "truthful statement"}),
    "ThemePair": ("cov_story", {1: "Mulan battle", 2: "scenic travel", 3: "university dormitory", 4: "card game"}),
    "Gender": ("cov_gender", {1: "male", 2: "female", 3: "other or not stated"}),
    "Age": ("cov_age_group", {1: "18-24", 2: "25-30", 3: "31-40", 4: "41-50", 5: "51+"}),
    "Education": ("cov_education", {1: "high school or below", 2: "junior college", 3: "bachelor", 4: "master", 5: "doctorate",
                                   6: "other or not stated"}),
}
# item prefix: (table suffix, number of items)
SCALES = {"PAI": ("perceived_ai", 3),
          "DC": ("disclosure_clarity", 3),
          "PR": ("realism", 5),
          "PA": ("authenticity", 5),
          "AT": ("ai_attitude", 5),
          "ER": ("emotional_resonance", 5),
          "CVI": ("watch_intention", 5)}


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
    d = pd.read_excel(fetch(URL), sheet_name="Analysis Data")
    assert len(d) == 832 and d["AnonID"].is_unique
    d["id"] = d["AnonID"]
    for c, (new, lab) in LABELS.items():
        d[new] = d[c].map(lab)
        assert d[new].notna().all(), c
    d["cov_ai_familiarity"] = d["AIFamiliarity"]
    d["cov_completion_time_s"] = d["Duration_sec"]
    for p, (name, n) in SCALES.items():
        ship(f"tang_2026_microdrama_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 7)


if __name__ == "__main__":
    main()
