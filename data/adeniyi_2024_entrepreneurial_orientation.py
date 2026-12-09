#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/2YZXLR
# DOI: 10.7910/DVN/2YZXLR (data)
#   Adeniyi A (2024). INDIVIDUAL ENTREPRENEURIAL ORIENTATION FOR ENTREPRENEURIAL READINESS: A SURVEY OF GRADUATING STUDENTS AT TVET COLLEGES IN NIGERIA [Data set]. Dataverse. https://doi.org/10.7910/DVN/2YZXLR
# License: CC0 1.0 (Dataverse record)
# Data: COPY (1).sav, 289 respondents, 1 strongly disagree - 6 strongly agree (SPSS value labels). Variable labels
#   name the blocks only (Risk-taking 1, INVT 1, PRCTV 1, ER 1); ER1 holds one 55, set missing. The self-efficacy
#   composites (ESE*) have no item columns in the file.
# Covariates: gender, department (11 trades), age band.
# Screens: 1 whole-row duplicate over items + covariates (a varied pair three rows apart); kept, pinned.
# PII: none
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/7511410?format=original'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 289
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {'Gender': 'cov_gender', 'Department': 'cov_department', 'Age': 'cov_age_band'}
COV_MAPS = {'cov_gender': {1.0: 'male', 2.0: 'female'},
 'cov_department': {1.0: 'automobile_engineering',
                    2.0: 'business_studies',
                    3.0: 'catering',
                    4.0: 'computer_science_engineering',
                    5.0: 'electrical_electronics_engineering',
                    6.0: 'graphic_arts',
                    7.0: 'mechanical_craft_engineering',
                    8.0: 'bricklaying_concrete',
                    9.0: 'garment_making',
                    10.0: 'plumbing_pipe_fitting',
                    11.0: 'welding_fabrication'},
 'cov_age_band': {1.0: 'below_20', 2.0: '20_24', 3.0: '25_29', 4.0: '30_34', 5.0: '35_plus'}}
RENAME = {}
BLOCKS = {'adeniyi_2024_risk_taking': ['RISK1', 'RISK2', 'RISK3', 'RISK4', 'RISK5'],
 'adeniyi_2024_innovativeness': ['INVT1', 'INVT2', 'INVT3', 'INVT4', 'INVT5', 'INVT6'],
 'adeniyi_2024_proactiveness': ['PRCTV1', 'PRCTV2', 'PRCTV3', 'PRCTV4'],
 'adeniyi_2024_readiness': ['ER1',
                            'ER2',
                            'ER3',
                            'ER4',
                            'ER5',
                            'ER6',
                            'ER7',
                            'ER8',
                            'ER9',
                            'ER10',
                            'ER11',
                            'ER12',
                            'ER13']}
# (lo, hi) response range per table
RANGES = {'adeniyi_2024_risk_taking': (1, 6),
 'adeniyi_2024_innovativeness': (1, 6),
 'adeniyi_2024_proactiveness': (1, 6),
 'adeniyi_2024_readiness': (1, 6)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'adeniyi_2024_readiness': [55]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'risk': 'composite score (block means / products), not carried',
 'invt': 'composite score (block means / products), not carried',
 'prctv': 'composite score (block means / products), not carried',
 'ESEBUS': 'composite score (block means / products), not carried',
 'ESEPLN': 'composite score (block means / products), not carried',
 'ESEMSH': 'composite score (block means / products), not carried',
 'ESEIMP': 'composite score (block means / products), not carried',
 'ETECH': 'composite score (block means / products), not carried',
 'EBMS': 'composite score (block means / products), not carried',
 'EPRS': 'composite score (block means / products), not carried',
 'SR': 'composite score (block means / products), not carried',
 'riskinvtprctv': 'composite score (block means / products), not carried',
 'ESE': 'composite score (block means / products), not carried',
 'ENTR': 'composite score (block means / products), not carried',
 'Respondents': 'respondent serial number (row index used)',
 'Ms': 'marital status, 288 of 289 single'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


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
