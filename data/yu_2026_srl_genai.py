#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35234920
# DOI: 10.6084/m9.figshare.35234920 (data)
#   Yu, G. (2026). Self-regulated learning: anonymized dataset and R Analysis scripts [Data set]. figshare.
#   https://doi.org/10.6084/m9.figshare.35234920
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: data.xlsx, 121 students. data_analysis.R explains the codes: Class 1 = AI-supported, 2 and 3 = comparison;
#   gender 1 = male, 2 = female; hukou 1 = urban, 2 = rural. wave 1 = pretest, 2 = posttest; PRE/POST is removed
#   from the item codes.
# Screens: alpha .87-.92; every student gave varied answers on the 24-item scale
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

URL = "https://ndownloader.figshare.com/files/72289453"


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
    d = pd.read_excel(fetch(URL), sheet_name="data")
    assert len(d) == 121 and d["ID"].is_unique and ((d["Class"] == 1) == (d["Group"] == 1)).all()
    d["id"], d["treat"], d["cluster_id"] = d["ID"], d["Group"], d["Class"]
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_hukou"] = d["Hukou"].map({1: "urban", 2: "rural"})
    front = ["id", "treat", "cluster_id", "cov_gender", "cov_hukou"]
    long = []
    for w, p in ((1, "PRE"), (2, "POST")):
        cols = [c for c in d if c.startswith(p)]
        long.append(d[front + cols].rename(columns=lambda c, p=p: c.removeprefix(p)).assign(wave=w))
    long = pd.concat(long)
    ship("yu_2026_srl", long, [f"SRL{i}" for i in range(1, 25)], 1, 5)
    ship("yu_2026_academic_self_efficacy", long, [f"ASE{i}" for i in range(1, 6)], 1, 5)


if __name__ == "__main__":
    main()
