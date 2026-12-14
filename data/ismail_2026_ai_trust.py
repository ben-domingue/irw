#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35234938
# DOI: 10.6084/m9.figshare.35234938 (data)
#   Ismail, M. (2026). Antecedents of Trust in Artificial Intelligence Among Open and Distance Learners Evidence
#   from Bifactor and Multiverse Analyses [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35234938
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: one .sav, 449 respondents (the abstract reports 455), 28 items on 1-5 and nothing else. The abstract names
#   the five dimensions, which match the codes PJ, PBU, PT, EDP and Anthro.
# Covariates: none in the deposit
# Screens: alpha .65-.87; 12 of 449 gave one answer throughout, kept
# PII: none; respondent ids are row numbers
# Item text: not shipped. The .sav has no variable or value labels.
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

URL = "https://ndownloader.figshare.com/files/72290845"
SCALES = {"PJ": ("justice", 5),
          "PBU": ("benefit", 7),
          "PT": ("trust", 6),
          "EDP": ("ethics_privacy", 5),
          "Anthro": ("anthropomorphism", 5)}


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
    assert len(d) == 449 and d.shape[1] == 28
    d["id"] = range(1, len(d) + 1)
    for p, (name, n) in SCALES.items():
        ship(f"ismail_2026_ai_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 5)


if __name__ == "__main__":
    main()
