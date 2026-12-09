#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/3ch4spjj3v
# DOI: 10.17632/3ch4spjj3v.2 (data)
#   Habibi M, Zamzani Z, Mustadi A, Jupriyanto J, Hidayah R, Chandra C (2024). Dataset Exploring the Effect of School Policy, Literacy Programs, and Literacy Instruction on School Literacy Culture [Data set]. Mendeley Data. https://doi.org/10.17632/3ch4spjj3v.2
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'Original Data' workbook (sheet Ke-11), 149 principals, 1-5; summary rows at the foot of the sheet are
#   dropped. Constructs from the record description (school policy, literacy program, instructional literacy, school
#   literacy climate); the questionnaire is in the deposit.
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
URL = 'https://data.mendeley.com/public-api/zip/3ch4spjj3v/download/2'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Dataset Exploring the Effect of School Policy, Literacy Programs, and Literacy Instruction on School Literacy Culture/Original Data_M. Habibi et al.xlsx'
N_ROWS = 149
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'habibi_2024_school_policy': ['SP1', 'SP2', 'SP3', 'SP4', 'SP5', 'SP6', 'SP7'],
 'habibi_2024_literacy_program': ['LP1', 'LP2', 'LP3', 'LP4', 'LP5', 'LP6', 'LP7', 'LP8'],
 'habibi_2024_literacy_instruction': ['IL1', 'IL2', 'IL3', 'IL4', 'IL5'],
 'habibi_2024_school_literacy_climate': ['SLC1', 'SLC2', 'SLC3', 'SLC4', 'SLC5', 'SLC6', 'SLC7']}
# (lo, hi) response range per table
RANGES = {'habibi_2024_school_policy': (1, 5),
 'habibi_2024_literacy_program': (1, 5),
 'habibi_2024_literacy_instruction': (1, 5),
 'habibi_2024_school_literacy_climate': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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
    """the sheet ends with summary rows (Mean, Median, ...) labelled in the first column; respondent rows have it blank"""
    first = d.columns[0]
    d = d[d[first].isna()].drop(columns=[first])
    return d.reset_index(drop=True)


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
