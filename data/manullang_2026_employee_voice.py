#!/usr/bin/env python3
# Source: https://zenodo.org/records/23361303
# DOI: 10.5281/zenodo.23361303 (data)
#   Manullang JF, Meinita, Rosa D, Hendriana E (2026). Employee Voice and Workplace Social Signals: Cleaned Survey
#   Dataset (2026) [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: Employee_Voice_Cleaned_Data.xlsx, sheet "after cleaning 257": 257 Indonesian employees in digital industries
#   (June 2026, five-point Likert per the record). The record names the five constructs: leader curiosity (LC),
#   inclusive climate (IC), workplace ostracism (WO), psychological safety (PS), employee voice (EV).
# Tables, item = the deposit's code, constructs as the record names them.
# Covariates (as labelled, slugged Indonesian): cov_employment_status, cov_tenure, cov_gender, cov_age_group,
#   cov_education, cov_job_level, cov_division. Not carried: the timestamp, a screening question constant "Ya",
#   Inisial (respondent initials + number, an identifier), Industri (free text).
# Screens: timestamps present; no whole-row duplicates; 6 rows repeat another's item pattern.
# PII: Inisial dropped (initials, not carried in any form).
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
URL = 'https://zenodo.org/api/records/23361303/files/Employee_Voice_Cleaned_Data.xlsx/content'
N_ROWS = 257
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Divisi': 'cov_division',
 'JK': 'cov_gender',
 'Level Jabatan': 'cov_job_level',
 'Masa Kerja': 'cov_tenure',
 'Pendidikan': 'cov_education',
 'Status': 'cov_employment_status',
 'Usia': 'cov_age_group'}
COV_MAPS = {}
BLOCKS = {'manullang_2026_leader_curiosity': ['LC1', 'LC2', 'LC3', 'LC4', 'LC5', 'LC6'],
 'manullang_2026_inclusive_climate': ['IC1', 'IC2', 'IC3', 'IC4', 'IC5', 'IC6', 'IC7', 'IC8', 'IC9'],
 'manullang_2026_workplace_ostracism': ['WO1',
                                        'WO2',
                                        'WO3',
                                        'WO4',
                                        'WO5',
                                        'WO6',
                                        'WO7',
                                        'WO8',
                                        'WO9',
                                        'WO10'],
 'manullang_2026_psychological_safety': ['PS1', 'PS2', 'PS3', 'PS4', 'PS5'],
 'manullang_2026_employee_voice': ['EV1', 'EV2', 'EV3', 'EV4', 'EV5', 'EV6', 'EV7']}
# (lo, hi) response range per table
RANGES = {'manullang_2026_leader_curiosity': (1, 5),
 'manullang_2026_inclusive_climate': (1, 5),
 'manullang_2026_workplace_ostracism': (1, 5),
 'manullang_2026_psychological_safety': (1, 5),
 'manullang_2026_employee_voice': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Atasan': 'screening question, constant',
 'Industri': 'free text',
 'Inisial': 'respondent initials, an identifier',
 'Timestamp': 'timestamp'}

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
