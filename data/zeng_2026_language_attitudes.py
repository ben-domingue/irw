#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35172358
# DOI: 10.6084/m9.figshare.35172358 (data)
#   Zeng, J. (2026). Language attitudes and motivation to learn English and Chinese: Evidence from ten national
#   groups [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35172358
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: S1 Dataset.xlsx: sheet "Data N906" (one row per respondent, 57 items, 1-5) and sheet "Codebook", which
#   assigns each item to a scale and calls the responses original 1-5 ratings.
# Not carried: Q40, Q41, Q76, Q77 (course intention, kept by the author as response-consistency checks)
# Covariates: none in the deposit, national group included
# Screens: alpha .82-.87; no straightlined respondent, no repeated response row
# PII: none; respondent ids are row numbers
# Item text: not shipped. The codebook gives dimensions, not wording.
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

URL = "https://ndownloader.figshare.com/files/72099418"
TABLES = {"English attitudes": ("zeng_2026_english_attitudes", 16), "English motivation": ("zeng_2026_english_motivation", 12),
          "Chinese attitudes": ("zeng_2026_chinese_attitudes", 14), "Chinese motivation": ("zeng_2026_chinese_motivation", 11)}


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
    book = pd.read_excel(fetch(URL), sheet_name=None)
    d, cb = book["Data N906"], book["Codebook"]
    assert len(d) == 906 and d["Participant_ID"].is_unique
    d["id"] = range(1, len(d) + 1)
    for scale, (name, n) in TABLES.items():
        items = cb.loc[cb["Scale / purpose"] == scale, "Variable"].tolist()
        assert len(items) == n
        ship(name, d, items, 1, 5)


if __name__ == "__main__":
    main()
