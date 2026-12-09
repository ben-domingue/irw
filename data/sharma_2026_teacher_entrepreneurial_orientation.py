#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/6kwzpv3266
# DOI: 10.17632/6kwzpv3266.1 (data)
#   Sharma VK, Fatima S, Bhadange S, Sharma A (2026). Dataset on Teachers’ Entrepreneurial Orientation and Students’ Entrepreneurial Mindset in NAAC-Accredited HEIs of Uttar Pradesh, India [Data set]. Mendeley Data. https://doi.org/10.17632/6kwzpv3266.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: Data.xslx.xlsx, sheet Data, 500 respondents, 1-5 (strongly disagree - strongly agree); Code Book.docx gives the
#   demographic codes, block names and item wording.
# Covariates: gender, age group, education, institution type, discipline, teaching experience band, designation.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: Code Book.docx carries the English item wording.
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://data.mendeley.com/public-api/zip/6kwzpv3266/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Dataset on Teachers’ Entrepreneurial Orientation a/Data.xslx.xlsx'
N_ROWS = 500
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender',
 'Age Group': 'cov_age_group',
 'Highest Educational Qualification': 'cov_education',
 'Type of Higher Education Institution': 'cov_institution_type',
 'Academic Discipline': 'cov_discipline',
 'Total Teaching Experience': 'cov_experience_band',
 'Current Designation': 'cov_designation'}
COV_MAPS = {'cov_gender': {1: 'male', 2: 'female'},
 'cov_age_group': {1: 'lt_30', 2: '30_39', 3: '40_49', 4: '50_59', 5: '60_plus'},
 'cov_education': {1: 'postgraduate', 2: 'mphil', 3: 'phd', 4: 'postdoctoral'},
 'cov_institution_type': {1: 'government',
                          2: 'government_aided',
                          3: 'private',
                          4: 'deemed_university',
                          5: 'state_private_university'},
 'cov_discipline': {1: 'management_commerce',
                    2: 'humanities_social_sciences',
                    3: 'science',
                    4: 'engineering_technology',
                    5: 'education'},
 'cov_experience_band': {1: 'lt_1', 2: '1_3', 3: '4_6', 4: '7_10', 5: 'gt_10'},
 'cov_designation': {1: 'assistant_professor',
                     2: 'associate_professor',
                     3: 'professor',
                     4: 'academic_coordinator',
                     5: 'head_dean'}}
RENAME = {}
BLOCKS = {'sharma_2026_teacher_eo_teo': ['TEO1', 'TEO2', 'TEO3', 'TEO4', 'TEO5', 'TEO6', 'TEO7', 'TEO8'],
 'sharma_2026_teacher_eo_readiness': ['TER1', 'TER2', 'TER3', 'TER4', 'TER5', 'TER6', 'TER7'],
 'sharma_2026_teacher_eo_teaching': ['ITP1', 'ITP2', 'ITP3', 'ITP4', 'ITP5', 'ITP6', 'ITP7'],
 'sharma_2026_teacher_eo_inst_support': ['ISE1', 'ISE2', 'ISE3', 'ISE4', 'ISE5', 'ISE6', 'ISE7'],
 'sharma_2026_teacher_eo_mindset': ['SEM1', 'SEM2', 'SEM3', 'SEM4', 'SEM5', 'SEM6', 'SEM7', 'SEM8'],
 'sharma_2026_teacher_eo_environment': ['ELE1', 'ELE2', 'ELE3', 'ELE4', 'ELE5', 'ELE6'],
 'sharma_2026_teacher_eo_overall': ['OP1', 'OP2', 'OP3', 'OP4', 'OP5', 'OP6']}
# (lo, hi) response range per table
RANGES = {'sharma_2026_teacher_eo_teo': (1, 5),
 'sharma_2026_teacher_eo_readiness': (1, 5),
 'sharma_2026_teacher_eo_teaching': (1, 5),
 'sharma_2026_teacher_eo_inst_support': (1, 5),
 'sharma_2026_teacher_eo_mindset': (1, 5),
 'sharma_2026_teacher_eo_environment': (1, 5),
 'sharma_2026_teacher_eo_overall': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'NAAC Accreditation Grade of Institution': 'institution-level grade'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Data', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    return d


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
