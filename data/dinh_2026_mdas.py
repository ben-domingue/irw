#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0362875.s007
# DOI: 10.1371/journal.pone.0362875.s007 (data)
#   Dinh, T. T., Le, H. T. T., Hoang, L. B., Hoang, L. K., Nguyen, T. V., & Nguyen, T. P. (2026). Validation dataset
#   used for psychometric validation of the Vietnamese MDAS (S7 File) [Data set]. PLOS ONE.
#   https://doi.org/10.1371/journal.pone.0362875
# License: CC BY 4.0 (stated on the record)
# Data: pone.0362875.s007.xlsx, 120 patients, the five MDAS items on 1-5
# Covariates: gioi (gender, 1-2), tuoi (age), lidokham (reason for visit, 1-6), tsu_chuarang___1-7 (dental treatment
#   history tick-boxes); the file does not explain the codes
# PII: none; respondent ids are row numbers
# Item text: not shipped. The file gives codes only.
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

URL = "https://ndownloader.figshare.com/files/72329225"
COVS = {"gioi": "cov_gender", "tuoi": "cov_age", "lidokham": "cov_visit_reason"} | {
    f"tsu_chuarang___{i}": f"cov_dental_history_{i}" for i in range(1, 8)}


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
    assert len(d) == 120 and d["record_id"].is_unique
    d["id"] = d["record_id"]
    ship("dinh_2026_mdas", d.rename(columns=COVS), [f"mdas_{i}" for i in range(1, 6)], 1, 5)


if __name__ == "__main__":
    main()
