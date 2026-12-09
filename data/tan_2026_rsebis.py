#!/usr/bin/env python3
# Source: https://zenodo.org/records/22174249
# DOI: 10.5281/zenodo.22174249 (data)
#   Tan Y, Shimada D, Fukushima K, Bunji K (2026). 「測定状況による潜在変数モデルへの影響:統計的因果推論に基づくモード効果の整理・展望」Rコードおよびデータセット [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22174249
# License: CC BY 4.0 (Zenodo record)
# Data: survey_data.csv, 1,180 respondents, RSeBIS Q10_S_01-16 coded 1 (never) - 5 (always). codebook.md (Japanese)
#   gives every item's wording; attention-check items once sat at positions 06 and 12 and were removed by the depositors
#   before publication (the columns hold the RSeBIS items the codebook lists).
# Covariates: industry (F/I/M), age in years, gender, response device (0 smartphone/tablet, 1 PC).
# Screens: 4 whole-row duplicates over items + covariates: three pairs of near-uniform patterns (all 5s but one or two
#   cells) and one pair of straightliners, each with matching industry, age, gender and device; kept, pinned.
# PII: none
# Item text: not shipped -- cheap later: codebook.md in the deposit gives the 16 Japanese statements.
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
URL = 'https://zenodo.org/api/records/22174249/files/survey_data.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 1180
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 4
ID_COL = None
COVS = {'job': 'cov_industry', 'age': 'cov_age', 'gender': 'cov_gender', 'device': 'cov_device_pc'}
COV_MAPS = {'cov_industry': {'F': 'finance_insurance', 'I': 'software', 'M': 'hospital_clinic'},
 'cov_gender': {'男性': 'male', '女性': 'female'}}
RENAME = {}
BLOCKS = {'tan_2026_rsebis': ['Q10_S_01',
                     'Q10_S_02',
                     'Q10_S_03',
                     'Q10_S_04',
                     'Q10_S_05',
                     'Q10_S_06',
                     'Q10_S_07',
                     'Q10_S_08',
                     'Q10_S_09',
                     'Q10_S_10',
                     'Q10_S_11',
                     'Q10_S_12',
                     'Q10_S_13',
                     'Q10_S_14',
                     'Q10_S_15',
                     'Q10_S_16']}
# (lo, hi) response range per table
RANGES = {'tan_2026_rsebis': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'household_income': 'income band, not carried',
 'occupation': 'employment type, not carried',
 'Q11': 'employer size',
 'Q13': 'involvement in security policy (single item)',
 'Q15': 'confidential-data handling frequency (single item)'}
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
