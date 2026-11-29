#!/usr/bin/env python3
# Source: https://zenodo.org/records/17075677
# DOI: 10.5281/zenodo.17075677 (data)
#   Syamsuar D, Ramadhan AA, Anlofen M (2025). Analysis of Gamification Effectiveness in Increasing Engagement and Sales
#   on Social E-commerce Platforms [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Data for Zenodo.xlsx", Sheet1: 129 Gen Z social-commerce users in Jakarta (the record reports 165 valid
#   responses; the deposit holds 129 rows, IDs 8-165), seven five-item blocks, 1-5. The record names every construct:
#   gamification elements (GE), social interaction (SI), user engagement (UE), perceived usefulness (PU), perceived
#   ease of use (PEOU), purchase intention (PI), actual use (AU). MV (constant 0) and UG are not carried.
# Tables syamsuar_2025_sc_<construct> (sc = social commerce; distinct from the same author's syamsuar_2025_* Shopee
#   and antivirus tables), item = the deposit's code, constructs as the record names them.
# Covariates: none in the file.
# Screens: no timestamp; no whole-row duplicates.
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
URL = 'https://zenodo.org/api/records/17075677/files/Data%20for%20Zenodo.xlsx/content'
N_ROWS = 129
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'syamsuar_2025_sc_gamification_elements': ['GE1', 'GE2', 'GE3', 'GE4', 'GE5'],
 'syamsuar_2025_sc_user_engagement': ['UE1', 'UE2', 'UE3', 'UE4', 'UE5'],
 'syamsuar_2025_sc_perceived_usefulness': ['PU1', 'PU2', 'PU3', 'PU4', 'PU5'],
 'syamsuar_2025_sc_social_interaction': ['SI1', 'SI2', 'SI3', 'SI4', 'SI5'],
 'syamsuar_2025_sc_purchase_intention': ['PI1', 'PI2', 'PI3', 'PI4', 'PI5'],
 'syamsuar_2025_sc_perceived_ease_of_use': ['PEoU1', 'PEoU2', 'PEoU3', 'PEoU4', 'PEoU5'],
 'syamsuar_2025_sc_actual_use': ['AU1', 'AU2', 'AU3', 'AU4', 'AU5']}
# (lo, hi) response range per table
RANGES = {'syamsuar_2025_sc_gamification_elements': (1, 5),
 'syamsuar_2025_sc_user_engagement': (1, 5),
 'syamsuar_2025_sc_perceived_usefulness': (1, 5),
 'syamsuar_2025_sc_social_interaction': (1, 5),
 'syamsuar_2025_sc_purchase_intention': (1, 5),
 'syamsuar_2025_sc_perceived_ease_of_use': (1, 5),
 'syamsuar_2025_sc_actual_use': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'MV': 'constant 0, undocumented', 'UG': 'undocumented score'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.dropna(how="all").reset_index(drop=True)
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
