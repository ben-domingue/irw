#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/26925895
# DOI: 10.6084/m9.figshare.26925895 (data)
#   Man H (2024). Start Task Crafting, Stay away from Cyberloafing.xls [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: the .xls's "data" sheet: 614 employees (id up to 1033, the depositor's numbering), headers naming each
#   construct and item number: task crafting 1-5 and passive / active cyberloafing 1-5 (1-6 observed), supervisor
#   developmental feedback 1-3 (1-5). Sums and means (task crfating, Mpassive ..., etc.) are not carried.
# Tables, item = the deposit's header (e.g. "task crfating1", spelling as deposited): _task_crafting (5),
#   _supervisor_feedback (3), _passive_cyberloafing (5), _active_cyberloafing (5).
# Covariates: cov_age (years), cov_tenure (years). Sex, education, job and rank are unlabelled codes, not carried.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: not shipped -- construct names only.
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
URL = 'https://ndownloader.figshare.com/files/48972499'
N_ROWS = 614
EXPECTED_DUP_ROWS = 0
ID_COL = 'id'
WAVE_COL = None
COVS = {'age': 'cov_age', 'tenure': 'cov_tenure'}
COV_MAPS = {}
BLOCKS = {'man_2024_task_crafting': ['task crfating1',
                            'task crfating2',
                            'task crfating3',
                            'task crfating4',
                            'task crfating5'],
 'man_2024_supervisor_feedback': ['supervisor developmental feedback1',
                                  'supervisor developmental feedback2',
                                  'supervisor developmental feedback3'],
 'man_2024_passive_cyberloafing': ['passive cyberloafing1',
                                   'passive cyberloafing2',
                                   'passive cyberloafing3',
                                   'passive cyberloafing4',
                                   'passive cyberloafing5'],
 'man_2024_active_cyberloafing': ['active cyberloafing1',
                                  'active cyberloafing2',
                                  'active cyberloafing3',
                                  'active cyberloafing4',
                                  'active cyberloafing5']}
# (lo, hi) response range per table
RANGES = {'man_2024_task_crafting': (1, 6),
 'man_2024_supervisor_feedback': (1, 5),
 'man_2024_passive_cyberloafing': (1, 6),
 'man_2024_active_cyberloafing': (1, 6)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Mactive cyberloafing': 'sum / mean / unlabelled code',
 'Mpassive cyberloafing': 'sum / mean / unlabelled code',
 'Msupervior developmental feedback': 'sum / mean / unlabelled code',
 'Mtask crafting': 'sum / mean / unlabelled code',
 'active cyberloafing': 'sum / mean / unlabelled code',
 'cyberloafing': 'sum / mean / unlabelled code',
 'education': 'sum / mean / unlabelled code',
 'job': 'sum / mean / unlabelled code',
 'passive cyberloafing': 'sum / mean / unlabelled code',
 'rank': 'sum / mean / unlabelled code',
 'sex': 'sum / mean / unlabelled code',
 'supervisor developmental feedback': 'sum / mean / unlabelled code',
 'task crfating': 'sum / mean / unlabelled code'}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name='data')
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
