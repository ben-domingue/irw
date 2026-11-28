#!/usr/bin/env python3
# Source: https://zenodo.org/records/18036859
# DOI: 10.5281/zenodo.18036859 (data)
#   Adesta R, Rizky G (2025). Determinants of Artificial Intelligence Adoption among SMEs: Evidence from Indonesia
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Data Kuesioner Zenodo.xlsx", Sheet1: a header row naming each construct with its abbreviation (e.g.
#   "Competitive Pressure (CP)"), a row of item codes, then 411 Indonesian SMEs; all 1-5.
# Tables, item = the deposit's code, constructs as the header names them: _ai_adoption (AI1-4),
#   _competitive_pressure (CP1-4), _top_mgmt_commitment (TMC1-4), _employee_adaptability (EA1-4), _external_support
#   (ES1-3), _org_readiness (OR1-4).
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
URL = 'https://zenodo.org/api/records/18036859/files/Data%20Kuesioner%20Zenodo.xlsx/content'
N_ROWS = 411
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'adesta_2025_ai_adoption': ['AI1', 'AI2', 'AI3', 'AI4'],
 'adesta_2025_competitive_pressure': ['CP1', 'CP2', 'CP3', 'CP4'],
 'adesta_2025_top_mgmt_commitment': ['TMC1', 'TMC2', 'TMC3', 'TMC4'],
 'adesta_2025_employee_adaptability': ['EA1', 'EA2', 'EA3', 'EA4'],
 'adesta_2025_external_support': ['ES1', 'ES2', 'ES3'],
 'adesta_2025_org_readiness': ['OR1', 'OR2', 'OR3', 'OR4']}
# (lo, hi) response range per table
RANGES = {'adesta_2025_ai_adoption': (1, 5),
 'adesta_2025_competitive_pressure': (1, 5),
 'adesta_2025_top_mgmt_commitment': (1, 5),
 'adesta_2025_employee_adaptability': (1, 5),
 'adesta_2025_external_support': (1, 5),
 'adesta_2025_org_readiness': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = [str(c).strip() for c in raw.iloc[1]]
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
