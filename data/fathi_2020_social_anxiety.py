#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/4jycfwhb4g
# DOI: 10.17632/4jycfwhb4g.2 (data)
#   Fathi S, Ahmadi M (2020). Data for: Development and use of a clinical decision support system for the diagnosis of social anxiety disorder [Data set]. Mendeley Data. https://doi.org/10.17632/4jycfwhb4g.2
# License: CC BY-NC 3.0 (Mendeley Data record)
# Data: final_data.csv, 214 people; the record description documents every attribute (0-10 fear ratings, yes/no
#   physical symptoms, demographic codes, diagnosis, SPIN and LSAS totals). Licence CC BY-NC 3.0.
# Covariates: age, gender, education, occupation, family history of anxiety or depression, SAD diagnosis.
# Screens: 2 whole-row duplicates over items + covariates: rows 40/41 and 176/177 are adjacent pairs with identical varied
#   answers and demographics; kept, pinned.
# PII: patient identification number replaced by the row index.
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://data.mendeley.com/public-api/zip/4jycfwhb4g/download/2'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Data for Development and use of a clinical decision support system for the diagnosis of social anxiety disorder/final_data.csv'
N_ROWS = 214
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = None
COVS = {'Age': 'cov_age',
 'Gender': 'cov_gender',
 'EducationLevel': 'cov_education',
 'Occupation': 'cov_occupation',
 'HasFamilyHistory': 'cov_family_history',
 'hasSAD': 'cov_has_sad'}
COV_MAPS = {'cov_gender': {1: 'male', 0: 'female'},
 'cov_education': {1: 'high_school', 2: 'diploma', 3: 'undergraduate', 4: 'bachelor', 5: 'master', 6: 'postgraduate'},
 'cov_occupation': {1: 'student', 2: 'faculty', 3: 'employee', 4: 'self_employed', 5: 'unemployed'},
 'cov_family_history': {1: 'yes', 0: 'no'},
 'cov_has_sad': {1: 'yes', 0: 'no'}}
RENAME = {}
BLOCKS = {'fathi_2020_sad_fears': ['ATF', 'EAF', 'TKF', 'CMT', 'DEF', 'SMF', 'ERF', 'DAF'],
 'fathi_2020_sad_physical': ['HR', 'SW', 'TR', 'DR', 'BR', 'CK', 'CP', 'NS', 'DZ', 'UR', 'UB', 'MD', 'TG']}
# (lo, hi) response range per table
RANGES = {'fathi_2020_sad_fears': (0, 10), 'fathi_2020_sad_physical': (0, 1)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'id': 'patient number (row index used)',
 'SPIN': 'Social Phobia Inventory total',
 'LSAS': 'Liebowitz Social Anxiety Scale total'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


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
