#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/32005956
# DOI: 10.6084/m9.figshare.32005956.v1 (data)
#   Chen Y (2026). How Does FinTech Adoption Enhance Environmental Performance? A Hybrid PLS-SEM-ANN Approach
#   [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: data.xlsx, Sheet1: 254 valid responses from interns, employees and managers at Chinese organisations; the
#   record says every construct is on a seven-point Likert scale, so 1-7. "No." is the depositor's own respondent
#   number (gaps up to 590: invalid responses were removed before deposit).
# Tables, item = the deposit's code, constructs named by the record: _fintech_adoption (FA1-5), _green_dynamic_
#   capability (GDC1-5), _green_innovation (GI1-4), _environmental_performance (ENP1-5).
# Covariates: none carried -- Gender, Age, Educational qualification, Occupation and Working experience are stored as
#   unlabelled codes (1-2, 1-7, 1-5, 1-7, 1-5) with no codebook.
# Screens: no timestamp column; no whole-row duplicates and no duplicate item patterns.
# PII: none.
# Item text: not shipped -- codes only in the deposit.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/63713955'
N_ROWS = 254
EXPECTED_DUP_ROWS = 0
ID_COL = 'No.'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'chen_2026_fintech_adoption': ['FA1', 'FA2', 'FA3', 'FA4', 'FA5'],
 'chen_2026_green_dynamic_capability': ['GDC1', 'GDC2', 'GDC3', 'GDC4', 'GDC5'],
 'chen_2026_green_innovation': ['GI1', 'GI2', 'GI3', 'GI4'],
 'chen_2026_environmental_performance': ['ENP1', 'ENP2', 'ENP3', 'ENP4', 'ENP5']}
# (lo, hi) response range per table
RANGES = {'chen_2026_fintech_adoption': (1, 7),
 'chen_2026_green_dynamic_capability': (1, 7),
 'chen_2026_green_innovation': (1, 7),
 'chen_2026_environmental_performance': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Age': 'unlabelled demographic code, no codebook',
 'Educational qualification': 'unlabelled demographic code, no codebook',
 'Gender': 'unlabelled demographic code, no codebook',
 'Occupation': 'unlabelled demographic code, no codebook',
 'Working experience': 'unlabelled demographic code, no codebook'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
