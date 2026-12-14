#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32504685
# DOI: 10.6084/m9.figshare.32504685 (data)
#   Flegr, J. (2026). Beyond Left and Right: Development, Cross-Cohort Evaluation, and Longitudinal Stability of the
#   Multidimensional Sociopolitical Attitudes Questionnaire - Data file [Data set]. figshare.
#   https://doi.org/10.6084/m9.figshare.32504685
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: MSPAQ_2024_adult_N5986.csv (71 items) and MSPAQ_2025_full_N3495.csv (80 items; X01-X71 are the same in
#   both). README: original agreement responses before reverse coding, 1 = strongly disagree, 5 = strongly agree,
#   nothing imputed. wave is the survey year.
# Ids: panel_code links 2,027 people across the waves; everyone else gets an id of their own. Two people of 2025
#   were in an unreleased part of 2024 and cannot be linked.
# Covariates: sex at birth, age, education (1-10) and settlement size (1-7), as documented. TIPI scores are averages
#   of two items and are not carried.
# Screens: 85 of 5,986 and 2 of 3,495 gave one answer throughout or none; those with no answers drop out (7,454
#   people in the files, 7,383 with a response)
# PII: none; respondent ids are row numbers
# Item text: not shipped. The README places the wording in Supplementary Table S1 of the article, which is not in
#   the deposit.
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

URLS = {2024: "https://ndownloader.figshare.com/files/72280375", 2025: "https://ndownloader.figshare.com/files/72280378"}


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
    waves = []
    for w, n, k in ((2024, 5986, 71), (2025, 3495, 80)):
        d = pd.read_csv(fetch(URLS[w]), encoding="utf-8-sig")
        assert len(d) == n
        d["wave"] = w
        d["cov_age"] = d["age_2024" if w == 2024 else "age_2025_approx"].astype("Int64")
        d["key"] = d["panel_code"].fillna(pd.Series([f"{w}_{i}" for i in range(n)], index=d.index))
        assert d["key"].is_unique
        waves.append(d)
    d = pd.concat(waves, ignore_index=True)
    d["id"] = pd.factorize(d["key"])[0] + 1
    assert d["id"].nunique() == 5986 + 3495 - 2027
    d["cov_gender"] = d["sex"].map({0: "female", 1: "male"})
    d["cov_education"] = d["education"].astype("Int64")
    d["cov_settlement_size"] = d["settlement_size"].astype("Int64")
    ship("flegr_2026_mspaq", d, [f"X{i:02d}" for i in range(1, 81)], 1, 5)


if __name__ == "__main__":
    main()
