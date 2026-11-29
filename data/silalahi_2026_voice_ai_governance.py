#!/usr/bin/env python3
# Source: https://zenodo.org/records/24518925
# DOI: 10.5281/zenodo.24518925 (data)
#   Silalahi S (2026). EMPLOYEE VOICE AND HUMAN JUDGEMENT IN RISK AND AI GOVERNANCE [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Dataset Zenodo.csv", 657 employees; AGENCY_GROUP (0/1) and five coded 1-5 blocks. The record has no
#   description or codebook, so none of the block codes is expanded and the tables keep them.
# Tables, item = the deposit's code: _srm (SRM1-6), _aig (AIG1-5), _svc (SVC1-4), _ad (AD1-4), _or (OR1-6).
# Covariates: cov_agency_group (0/1, unlabelled; kept as given).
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
URL = 'https://zenodo.org/api/records/24518925/files/Dataset%20Zenodo.csv/content'
N_ROWS = 657
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'AGENCY_GROUP': 'cov_agency_group'}
COV_MAPS = {}
BLOCKS = {'silalahi_2026_srm': ['SRM1', 'SRM2', 'SRM3', 'SRM4', 'SRM5', 'SRM6'],
 'silalahi_2026_aig': ['AIG1', 'AIG2', 'AIG3', 'AIG4', 'AIG5'],
 'silalahi_2026_svc': ['SVC1', 'SVC2', 'SVC3', 'SVC4'],
 'silalahi_2026_ad': ['AD1', 'AD2', 'AD3', 'AD4'],
 'silalahi_2026_or': ['OR1', 'OR2', 'OR3', 'OR4', 'OR5', 'OR6']}
# (lo, hi) response range per table
RANGES = {'silalahi_2026_srm': (1, 5),
 'silalahi_2026_aig': (1, 5),
 'silalahi_2026_svc': (1, 5),
 'silalahi_2026_ad': (1, 5),
 'silalahi_2026_or': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_csv(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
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
