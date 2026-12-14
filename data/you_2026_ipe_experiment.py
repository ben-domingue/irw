#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35145226
# DOI: 10.6084/m9.figshare.35145226 (data)
#   You, Z. (2026). Artificial Intelligence in Ideological and Political Education: A Quasi-Experimental
#   Investigation of Student Development [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35145226
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Dataset.xlsx, sheets PRE and POST, 412 students in both. 206 control (treat 0), 206 AI-augmented (treat 1).
#   wave 1 = pretest, 2 = posttest; the _PRE/_POST suffix is removed from the item codes.
# Scales: the deposit has no codebook. The codes are PE, IB, LO, IR and SR, five items each, 1-5. The abstract names
#   political engagement and social responsibility, which fit PE and SR; IB, LO and IR are not explained, so the
#   tables carry the file codes.
# Screens: alpha .74-.91; within-group pre-post correlations .41-.62
# PII: none; respondent ids are row numbers
# Item text: not shipped. The deposit gives item codes only.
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

URL = "https://ndownloader.figshare.com/files/71976247"
COVS = {"GENDER": "cov_gender", "ACADEMIC_LEVEL": "cov_academic_level", "FIELD_STUDY": "cov_field",
        "GEOGRAPHIC": "cov_residence"}
SCALES = ("PE", "IB", "LO", "IR", "SR")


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
    waves = []
    for w, s in ((1, "PRE"), (2, "POST")):
        d = book[s].rename(columns=COVS).rename(columns=lambda c: c.removesuffix("_" + s))
        assert len(d) == 412 and d["ID"].is_unique
        d["id"], d["wave"] = d["ID"], w
        d["treat"] = d["GROUP"].map({"Control group": 0, "Experimental group": 1})
        assert d["treat"].notna().all()
        waves.append(d)
    d = pd.concat(waves)
    for p in SCALES:
        ship(f"you_2026_ipe_{p.lower()}", d, [f"{p}{i}" for i in range(1, 6)], 1, 5)


if __name__ == "__main__":
    main()
