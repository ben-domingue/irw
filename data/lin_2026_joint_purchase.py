#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35146774
# DOI: 10.6084/m9.figshare.35146774 (data)
#   Lin, W.-S., & Huynh, N. V. (2026). Dataset for "How AI agents and IT affordances persuade in joint purchases?
#   Shared purchase intention and the moderating role of IT mindfulness" [Data set]. figshare.
#   https://doi.org/10.6084/m9.figshare.35146774
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Data.xlsx, 227 respondents, 53 items on a 7-point agreement scale. The record description names the 11
#   scales and their item codes.
# Covariates: gender, age group, shopping frequency, income, education and employment are codes; the deposit does
#   not say what the codes mean
# Screens: alpha .90-.97; 7 of 227 gave one answer throughout, kept
# PII: none; the Qualtrics response id is replaced by a row number
# Item text: not shipped. The deposit gives codes; the record says the wording is in the article's appendix.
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

URL = "https://ndownloader.figshare.com/files/71984869"
COVS = {"Gender": "cov_gender", "Age": "cov_age_group", "Shopping online frequency": "cov_online_shopping_frequency",
        "Household income": "cov_household_income", "Education": "cov_education", "Employment": "cov_employment"}
# item prefix: (table suffix, number of items)
SCALES = {"AIAPU": ("usefulness", 5),
          "AIAT": ("agent_trust", 5),
          "AIRQ": ("recommendation_quality", 5),
          "VA": ("visibility", 4),
          "MA": ("metavoicing", 5),
          "PA": ("presence", 5),
          "GSA": ("guidance", 4),
          "CoEA": ("coexperience", 5),
          "PP": ("persuasiveness", 5),
          "ITM": ("it_mindfulness", 5),
          "SPI": ("shared_purchase", 5)}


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
    d = pd.read_excel(fetch(URL), sheet_name="Data")
    d.columns = d.columns.str.strip()
    assert len(d) == 227 and d["Response ID"].is_unique
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for p, (name, n) in SCALES.items():
        ship(f"lin_2026_aiagent_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 7)


if __name__ == "__main__":
    main()
