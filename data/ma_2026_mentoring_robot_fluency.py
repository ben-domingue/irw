#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35249971
# DOI: 10.6084/m9.figshare.35249971 (data)
#   Ma, L., Lin, S., Zhu, Q., Li, Y., & Liu, A. (2026). SPSS Data and Analysis Outputs for How Mentoring
#   Relationships Shape Human-Robot Collaboration Fluency: The Mediating Role of Human-Robot Trust and the
#   Moderating Role of Salary Satisfaction [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35249971
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Study 2 - Three-Wave Survey Data.sav, 475 matched respondents. Each scale was asked in one wave only
#   (mentoring T1, trust T2, fluency and salary satisfaction T3), so there is no wave column. Mentoring items are
#   numbered 1-16 with no item 8. Mean scores not carried.
# Not used: Study 1, where Weibo posts were coded for three constructs
# Covariates: codes; the .sav has no value labels
# Screens: alpha .78-.97; 33 of 475 gave one answer throughout, kept
# PII: none; respondent ids are row numbers
# Item text: not shipped. Variable labels are positional ("T1 Mentoring Relationships - Item 1"); no value labels.
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://ndownloader.figshare.com/files/72356218"
COVS = {"gender": "cov_gender", "age": "cov_age_group", "educ": "cov_education", "tenure": "cov_tenure", "joblevel": "cov_job_level"}
SCALES = {"mentoring": ("mrel_", 15), "robot_trust": ("htrust_", 2), "robot_fluency": ("hrcf_", 3),
          "salary_satisfaction": ("satpay_", 8)}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def read_sav(url, ext=".sav"):
    with tempfile.NamedTemporaryFile(suffix=ext) as f:
        f.write(fetch(url).getvalue())
        f.flush()
        return pyreadstat.read_sav(f.name)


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
    d, _ = read_sav(URL)
    assert len(d) == 475
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for name, (p, n) in SCALES.items():
        items = [c for c in d if c.startswith(p)]
        assert len(items) == n, name
        ship(f"ma_2026_{name}", d, items, 1, 5)


if __name__ == "__main__":
    main()
