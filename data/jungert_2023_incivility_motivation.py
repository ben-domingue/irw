#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/xr2w9g23s8
# DOI: 10.17632/xr2w9g23s8 (data)
#   Jungert T (2023). Incivility and work motivation [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: "Incivility and work motivation.xlsx", Blad1: 481 Swedish health-sector employees. Item codes name their
#   scales: INCCW1-7 (co-worker incivility, 1-5), the work-motivation items Ex1-6 (external), Inap/Inav (introjected
#   approach / avoidance), Iden1-3 (identified), Intrinsic4-6 (as deposited, one spelled "Intrinisic6") and Amot1-3
#   (amotivation), all 1-7, and need-support items RelSup/ASup/RSup/CSup (1-7). No codebook.
# Tables, item = the deposit's code: _coworker_incivility, _work_motivation (all regulation types), _need_support.
# Covariates: cov_age, cov_work_experience (years). Gender and occupation are unlabelled codes; the free-text job
#   title (Position) and the duration are not carried.
# Screens: no timestamp; no whole-row duplicates.
# PII: none (Position is a job title, not carried).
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
URL = 'https://data.mendeley.com/public-files/datasets/xr2w9g23s8/files/6857e88a-4667-4aff-8572-e3d5b9102f8f/file_downloaded'
N_ROWS = 481
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Age': 'cov_age', 'WorkExp': 'cov_work_experience'}
COV_MAPS = {}
BLOCKS = {'jungert_2023_coworker_incivility': ['INCCW1', 'INCCW2', 'INCCW3', 'INCCW4', 'INCCW5', 'INCCW6', 'INCCW7'],
 'jungert_2023_work_motivation': ['Ex1',
                                  'Ex2',
                                  'Ex3',
                                  'Ex4',
                                  'Ex5',
                                  'Ex6',
                                  'Inap1',
                                  'Inap2',
                                  'Inav1',
                                  'Inav2',
                                  'Iden1',
                                  'Iden2',
                                  'Iden3',
                                  'Intrinsic4',
                                  'Intrinsic5',
                                  'Intrinisic6',
                                  'Amot1',
                                  'Amot2',
                                  'Amot3'],
 'jungert_2023_need_support': ['RelSup1',
                               'ASup1',
                               'RSup1',
                               'CSup1',
                               'RSup2',
                               'ASup2',
                               'RSup3',
                               'CSup2',
                               'RSup4',
                               'CSup3',
                               'RSup5']}
# (lo, hi) response range per table
RANGES = {'jungert_2023_coworker_incivility': (1, 5),
 'jungert_2023_work_motivation': (1, 7),
 'jungert_2023_need_support': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Durationinseconds': 'unlabelled code / job title / duration',
 'Gender': 'unlabelled code / job title / duration',
 'Occupation': 'unlabelled code / job title / duration',
 'Position': 'unlabelled code / job title / duration'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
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
