#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/9hwmv8t36b
# DOI: 10.17632/9hwmv8t36b.1 (data)
#   Liu X (2025). Spillover Effects of Green Human Resource Management on Employee Health from the Perspective of Organizational Change [Data set]. Mendeley Data. https://doi.org/10.17632/9hwmv8t36b.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: data417.xlsx, 417 employees. GH (green HRM, headers' composite 绿色HRM), CO (organizational green climate,
#   组织绿色氛围) and CC (coworker green climate, 同事绿色氛围) 1-7; PAb/NAb positive/negative affect 1-5 (composites
#   积极情绪b / 消极情绪b equal the item means exactly). The time-a affect items are in the file only as composites.
# Cleaning: one cell GH1 = 9 (every other GH value 1-7) set missing as a data-entry error.
# Covariates: gender, age band, education, marital status, income band, work-years band, company-tenure band, position type (deposited codes).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- codes only in the deposit.
import io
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

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://data.mendeley.com/public-api/zip/9hwmv8t36b/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Spillover Effects of Green Human Resource Management on Employee Health from the Perspective of Organizational Change/data417.xlsx'
N_ROWS = 417
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'性别': 'cov_gender',
 '年龄': 'cov_age_band',
 '受教育程度': 'cov_education',
 '婚姻状况': 'cov_marital_status',
 '月收入': 'cov_income_band',
 '工龄': 'cov_work_years_band',
 '司龄': 'cov_company_tenure_band',
 '职位类型': 'cov_position_type'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'liu_2025_ghrm_ghrm': ['GH1', 'GH2', 'GH3', 'GH4', 'GH5', 'GH6'],
 'liu_2025_ghrm_org_green_climate': ['CO1', 'CO2', 'CO3', 'CO4'],
 'liu_2025_ghrm_coworker_green_climate': ['CC1', 'CC2', 'CC3', 'CC4'],
 'liu_2025_ghrm_positive_affect': ['PAb1', 'PAb2', 'PAb3', 'PAb4'],
 'liu_2025_ghrm_negative_affect': ['NAb1', 'NAb2', 'NAb3', 'NAb4']}
# (lo, hi) response range per table
RANGES = {'liu_2025_ghrm_ghrm': (1, 7),
 'liu_2025_ghrm_org_green_climate': (1, 7),
 'liu_2025_ghrm_coworker_green_climate': (1, 7),
 'liu_2025_ghrm_positive_affect': (1, 5),
 'liu_2025_ghrm_negative_affect': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'liu_2025_ghrm_ghrm': [9]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'积极情绪a': 'composite (block mean) or derived column',
 '积极情绪b': 'composite (block mean) or derived column',
 '消极情绪a': 'composite (block mean) or derived column',
 '消极情绪b': 'composite (block mean) or derived column',
 '绿色HRM': 'composite (block mean) or derived column',
 '组织绿色氛围': 'composite (block mean) or derived column',
 '同事绿色氛围': 'composite (block mean) or derived column',
 'NAb测量题项3': 'composite (block mean) or derived column',
 'PAa': 'composite (block mean) or derived column',
 'PAb': 'composite (block mean) or derived column',
 'H': 'single item (H, 1-5; not documented)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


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
