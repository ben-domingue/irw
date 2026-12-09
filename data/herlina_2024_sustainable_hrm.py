#!/usr/bin/env python3
# Source: https://zenodo.org/records/13935704
# DOI: 10.5281/zenodo.13935704 (data)
#   Herlina MG (2024). Integrating Sustainable HRM, AI, and Employee Well-Being to Enhance Engagement in Greater Jakarta: An SDG 3 Perspective [Data set]. Zenodo. https://doi.org/10.5281/zenodo.13935704
# License: CC BY 4.0 (Zenodo record)
# Data: 'Open Data 63 ICEGC2024.xlsx', 360 employees, 1-4, codes only. Block membership from the code prefixes and
#   the record title.
# Dropped: the AI block. Two of its items carry an asterisk (AI6*, AI7*, the usual reverse-key mark) yet correlate
#   with the rest of the block like the others (item-rest r 0.27-0.28), so whether they are stored reversed cannot be verified.
# Screens: 4 whole-row duplicates over the 50 shipped items: data rows 264/266/268/270 (and 11/113, a straightliner pair; 1-based).
#   Rows 262-270 are consecutive and alternate 3,4,3,4 on nearly every item (9 of 360 rows); kept as deposited, pinned.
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
URL = 'https://zenodo.org/api/records/13935704/files/Open%20Data%2063%20ICEGC2024.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 360
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 4
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'herlina_2024_sustainable_hrm': ['SC_1',
                                  'SC_2',
                                  'StC_3',
                                  'PE_4',
                                  'PE_5',
                                  'Et_6',
                                  'Et_7',
                                  'StC_8',
                                  'SC_9',
                                  'StC_10',
                                  'PE_11',
                                  'StC_12',
                                  'PE_13',
                                  'StC_14'],
 'herlina_2024_employee_wellbeing': ['W1_1',
                                     'PR1_2',
                                     'S1_3',
                                     'P1_4',
                                     'R1_5',
                                     'CO1_6',
                                     'W2_7',
                                     'P2_8',
                                     'PR2_9',
                                     'S2_10',
                                     'CO2_11',
                                     'R3_12',
                                     'S3_13',
                                     'P4_14',
                                     'R3_15',
                                     'CO3_16',
                                     'W3_17',
                                     'P4_18',
                                     'P5_19',
                                     'S4_20',
                                     'PR4_21',
                                     'CO4_22',
                                     'W4_23'],
 'herlina_2024_work_engagement': ['VI1_1',
                                  'DE1_2',
                                  'AB1_3',
                                  'DE2_4',
                                  'AB2_5',
                                  'DE3_6',
                                  'VI3_7',
                                  'AB3_8',
                                  'DE4_9',
                                  'AB4_10',
                                  'VI4_11',
                                  'DE5_12',
                                  'VI6_13']}
# (lo, hi) response range per table
RANGES = {'herlina_2024_sustainable_hrm': (1, 4),
 'herlina_2024_employee_wellbeing': (1, 4),
 'herlina_2024_work_engagement': (1, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'AI1': 'AI block, dropped (see notes)',
 'AI2': 'AI block, dropped (see notes)',
 'AI3': 'AI block, dropped (see notes)',
 'AI4': 'AI block, dropped (see notes)',
 'AI5': 'AI block, dropped (see notes)',
 'AI6*': 'AI block, dropped (see notes)',
 'AI7*': 'AI block, dropped (see notes)',
 'AI8': 'AI block, dropped (see notes)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Open Data', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """headers are typed with stray brackets, dots and spaces ('(SC_1)', 'StC_3)', ' (PE_11)', '(AI6*)'); cleaned to the
    bare code. The AI block is not carried (see header)."""
    return d.rename(columns=lambda c: re.sub(r"[^A-Za-z0-9_*]", "", str(c)))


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
