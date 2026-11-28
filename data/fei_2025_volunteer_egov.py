#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/Q8G5SQ
# DOI: 10.7910/DVN/Q8G5SQ (data)
#   Fei S (2025). Volunteer Service Impact on E-Government Adoption Dataset [Data set]. Harvard Dataverse.
# License: CC0 1.0 (Dataverse dataset licence)
# Data: 2025CIT474.xlsx: 474 participants in volunteer-led digital training. The record names information quality,
#   perceived compatibility, relative advantage and e-government use; no codebook. Paper: Fei S (2026), Exploring the
#   role of volunteer service usage in E-government adoption, Cities, doi:10.1016/j.cities.2026.107262; its abstract
#   names information quality, compatibility, relative advantages and "reliability of local authority services" as
#   influences on "citizens' intention to engage in community activities, satisfaction, and actual adoption".
# Tables, item = the deposit's code: _relative_advantage (RA1-4, 1-5), _compatibility (CP1-4, 1-5),
#   _participation_intention (IU1-6, 1-5; the abstract's intention to engage in community activities),
#   _information_quality (IQ1-5, 1-6), _satisfaction (SF1-6, 1-6), _adoption (AD1-3, 1-5), _reliability (RL1-5, 1-5;
#   reliability of local authority services). Ranges as observed.
# Covariates: none carried (gd, age, ex, edu and vol are unlabelled codes).
# Screens: no timestamp; 2 rows repeat another in every column; pinned below.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/13228743'
N_ROWS = 474
EXPECTED_DUP_ROWS = 2
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'fei_2025_satisfaction': ['SF1', 'SF2', 'SF3', 'SF4', 'SF5', 'SF6'],
 'fei_2025_relative_advantage': ['RA1', 'RA2', 'RA3', 'RA4'],
 'fei_2025_compatibility': ['CP1', 'CP2', 'CP3', 'CP4'],
 'fei_2025_participation_intention': ['IU1', 'IU2', 'IU3', 'IU4', 'IU5', 'IU6'],
 'fei_2025_adoption': ['AD1', 'AD2', 'AD3'],
 'fei_2025_information_quality': ['IQ1', 'IQ2', 'IQ3', 'IQ4', 'IQ5'],
 'fei_2025_reliability': ['RL1', 'RL2', 'RL3', 'RL4', 'RL5']}
# (lo, hi) response range per table
RANGES = {'fei_2025_satisfaction': (1, 6),
 'fei_2025_relative_advantage': (1, 5),
 'fei_2025_compatibility': (1, 5),
 'fei_2025_participation_intention': (1, 5),
 'fei_2025_adoption': (1, 5),
 'fei_2025_information_quality': (1, 6),
 'fei_2025_reliability': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'age': 'unlabelled code',
 'edu': 'unlabelled code',
 'ex': 'unlabelled code',
 'gd': 'unlabelled code',
 'vol': 'unlabelled code'}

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
