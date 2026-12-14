#!/usr/bin/env python3
# Source: https://zenodo.org/records/24990765
# DOI: 10.5281/zenodo.24990765 (data)
#   Raharjo, A. C., Ramadhani, E. A., & Hamali, S. (2026). The Effect of Leaders' Emotional Intelligence on
#   Generation Z Employees' Turnover Intention: The Mediating Role of Psychological Safety [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.24990765
# License: CC BY 4.0 (stated on the record)
# Data: one .csv, 145 respondents, 11 items on 1-6 and nothing else. The codes match the title: LEI leaders'
#   emotional intelligence, PS psychological safety, ETI employee turnover intention.
# Covariates: none in the deposit
# Screens: alpha .77-.90; 3 respondents gave one answer throughout, kept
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

URL = ("https://zenodo.org/api/records/24990765/files/The%20Effect%20of%20Leaders%E2%80%99%20Emotional%20Intelligence%20on"
       "%20Generation%20Z%20Employees%E2%80%99%20Turnover%20Intention%20The%20Mediating%20Role%20of%20Psychological%20Safety"
       ".csv/content")
SCALES = {"leader_ei": ("LEI", 4), "psychological_safety": ("PS", 4), "turnover_intention": ("ETI", 3)}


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
    d = pd.read_csv(fetch(URL), sep=None, engine="python", encoding="utf-8-sig")
    assert len(d) == 145 and d.shape[1] == 11
    d["id"] = range(1, len(d) + 1)
    for name, (p, n) in SCALES.items():
        ship(f"raharjo_2026_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 6)


if __name__ == "__main__":
    main()
