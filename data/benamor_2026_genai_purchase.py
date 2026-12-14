#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35144398
# DOI: 10.6084/m9.figshare.35144398 (data)
#   Ben Amor, F. (2026). Data of Purchase intention, Familiarity, Credibility, Perceived Utility, and Emotional
#   Trust [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35144398
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Dataset.xlsx, sheet GenAI_Data, 346 respondents, 22 items on 1-7. The title names the five scales; the codes
#   TRUST, PI, PUR, FAM and CRED match them.
# Covariates: codes; the deposit does not say what they mean
# Screens: alpha .82-.90; 16 of 346 gave one answer throughout, kept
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

URL = "https://ndownloader.figshare.com/files/71968480"
COVS = {"Gender": "cov_gender", "Occupation": "cov_occupation", "Studies": "cov_education", "Usage_frequency": "cov_use_frequency",
        "GenAI_Experience": "cov_genai_experience", "Usage_Goal": "cov_use_goal", "Most_Used_GenAI": "cov_most_used_tool"}
SCALES = {"TRUST": ("trust", 3),
          "PI": ("purchase_intention", 5),
          "PUR": ("utility", 6),
          "FAM": ("familiarity", 5),
          "CRED": ("credibility", 3)}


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
    d = pd.read_excel(fetch(URL), sheet_name="GenAI_Data")
    assert len(d) == 346
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for p, (name, n) in SCALES.items():
        ship(f"benamor_2026_genai_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 7)


if __name__ == "__main__":
    main()
