#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/30427051
# DOI: 10.6084/m9.figshare.30427051 (data)
#   Inayah NFA, Imanuel Y, Fredecia HO, Wijaya M (2026). Dataset, Operational Variable, and Statistical Result Table for
#   Exploring Students' Perceptions of Gamification in ERP Education to Improve Learning Outcomes [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: "Final Responden.xls": 150 undergraduates in business and information systems programmes, 1-5. The record names
#   the eight constructs, in the file's order: task structure (TS), student anxiety (SA), student interest (SI),
#   performance expectancy (PE), effort expectancy (EE), attitude (AT), student satisfaction (SS), perceived learning
#   outcomes (LO); the deposit's OPERATIONAL VARIABLE TABLE.pdf gives the items.
# Tables, item = the deposit's code, constructs as the record names them.
# Covariates: none in the file.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: in OPERATIONAL VARIABLE TABLE.pdf; not shipped this batch.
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
URL = 'https://ndownloader.figshare.com/files/59111261'
N_ROWS = 150
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'inayah_2026_task_structure': ['TS1', 'TS2', 'TS3', 'TS4'],
 'inayah_2026_student_anxiety': ['SA1', 'SA2', 'SA3'],
 'inayah_2026_student_interest': ['SI1', 'SI2', 'SI3', 'SI4'],
 'inayah_2026_performance_expectancy': ['PE1', 'PE2', 'PE3', 'PE4', 'PE5'],
 'inayah_2026_effort_expectancy': ['EE1', 'EE2', 'EE3', 'EE4', 'EE5'],
 'inayah_2026_attitude': ['AT1', 'AT2', 'AT3', 'AT4', 'AT5'],
 'inayah_2026_student_satisfaction': ['SS1', 'SS2', 'SS3'],
 'inayah_2026_learning_outcomes': ['LO1', 'LO2', 'LO3', 'LO4']}
# (lo, hi) response range per table
RANGES = {'inayah_2026_task_structure': (1, 5),
 'inayah_2026_student_anxiety': (1, 5),
 'inayah_2026_student_interest': (1, 5),
 'inayah_2026_performance_expectancy': (1, 5),
 'inayah_2026_effort_expectancy': (1, 5),
 'inayah_2026_attitude': (1, 5),
 'inayah_2026_student_satisfaction': (1, 5),
 'inayah_2026_learning_outcomes': (1, 5)}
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
