#!/usr/bin/env python3
# Source: https://zenodo.org/records/13980352
# DOI: 10.5281/zenodo.13980352 (data)
#   Hamali S (2024). Raw data_Effect of Security_Privacy and Customer Satisfaction on E Commerce Consumer Trust [Data
#   set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: the deposit's one workbook, Sheet1: 101 Indonesian e-commerce consumers, blocks KAM1-6, PRI1-6, KPU1-4, KEP1-7,
#   1-6 (six-point as observed). The codes are the Indonesian initials of the title's four constructs: keamanan
#   (security), privasi (privacy), kepuasan (satisfaction), kepercayaan (trust). A different study from hamali_2025_*
#   (zenodo 15768030, AI service experience), whose record carries this one's title by mistake.
# Tables, item = the deposit's code: _security, _privacy, _satisfaction, _trust.
# Covariates: none in the file.
# Screens: no timestamp; 2 rows repeat another's answers, both straightliners; pinned below.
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
URL = 'https://zenodo.org/api/records/13980352/files/Data_Effect%20of%20Security_Privacy%20and%20Customer%20Satisfaction%20on%20E%20Commerce%20Consumer%20Trust.xlsx/content'
N_ROWS = 101
EXPECTED_DUP_ROWS = 2
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'hamali_2024_security': ['KAM1', 'KAM2', 'KAM3', 'KAM4', 'KAM5', 'KAM6'],
 'hamali_2024_privacy': ['PRI1', 'PRI2', 'PRI3', 'PRI4', 'PRI5', 'PRI6'],
 'hamali_2024_satisfaction': ['KPU1', 'KPU2', 'KPU3', 'KPU4'],
 'hamali_2024_trust': ['KEP1', 'KEP2', 'KEP3', 'KEP4', 'KEP5', 'KEP6', 'KEP7']}
# (lo, hi) response range per table
RANGES = {'hamali_2024_security': (1, 6),
 'hamali_2024_privacy': (1, 6),
 'hamali_2024_satisfaction': (1, 6),
 'hamali_2024_trust': (1, 6)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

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
