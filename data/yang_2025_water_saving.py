#!/usr/bin/env python3
# Source: https://zenodo.org/records/15702062
# DOI: 10.5281/zenodo.15702062 (data)
#   Yang G (2025). How place attachment matters in domestic water saving intention, data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15702062
# License: CC BY 4.0 (Zenodo record)
# Data: 'How Place Attachment Matters in Domestic Water-saving Intention.xlsx', sheet Data, 404 respondents, 1-7, codes
#   only. The author's earlier deposit (Zenodo 14898442) holds the same rows less one and is not used. Not carried:
#   household size counts, education, income (free numbers), and the Code column.
# Covariates: gender, age, years of residence.
# Screens: 6 whole-row duplicates over items + gender, age and residence: rows 320-323 (with 319 differing on one item) are four
#   adjacent respondents with the same 19 answers, age 42, gender and residence time, differing in income and household
#   counts; the other three are all-7 pairs. Kept, pinned.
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
URL = 'https://zenodo.org/api/records/15702062/files/How%20Place%20Attachment%20Matters%20in%20Domestic%20Water-saving%20Intention.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 404
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 6
ID_COL = None
COVS = {'gender': 'cov_gender', 'age': 'cov_age', 'residence_years': 'cov_residence_years'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'yang_2025_water_saving_attitude': ['ATT1', 'ATT2', 'ATT3'],
 'yang_2025_water_saving_pbc': ['PBC1', 'PBC2', 'PBC3'],
 'yang_2025_water_saving_place_dependence': ['PD1', 'PD2', 'PD3'],
 'yang_2025_water_saving_place_identity': ['PI1', 'PI2', 'PI3'],
 'yang_2025_water_saving_subjective_norm': ['SN1', 'SN2', 'SN3'],
 'yang_2025_water_saving_intention': ['WSI1', 'WSI2', 'WSI3', 'WSI4']}
# (lo, hi) response range per table
RANGES = {'yang_2025_water_saving_attitude': (1, 7),
 'yang_2025_water_saving_pbc': (1, 7),
 'yang_2025_water_saving_place_dependence': (1, 7),
 'yang_2025_water_saving_place_identity': (1, 7),
 'yang_2025_water_saving_subjective_norm': (1, 7),
 'yang_2025_water_saving_intention': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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
    """Gender is coded 1 male / 0 female with 'Prefer not to answer' text; Age and residence time are years."""
    d = d[d["ATT1"].notna()].reset_index(drop=True)
    d["gender"] = d["Gender (1: male, 0: female)"].map({1: "male", 0: "female"})
    d["age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["residence_years"] = pd.to_numeric(d["Residence time (year)"], errors="coerce")
    return d[["gender", "age", "residence_years"] + ['ATT1', 'ATT2', 'ATT3', 'PBC1', 'PBC2', 'PBC3', 'PD1', 'PD2', 'PD3', 'PI1', 'PI2', 'PI3', 'SN1', 'SN2', 'SN3', 'WSI1', 'WSI2', 'WSI3', 'WSI4']]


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
