#!/usr/bin/env python3
# Source: https://zenodo.org/records/17015462
# DOI: 10.5281/zenodo.17015462 (data)
#   Marsintauli F (2025). E-Government and Taxpayer Interaction in the Digital Age: Insights from the e-Bupot 21/26
#   Implementation [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Dataset eBupot UTAUT3.xlsx", Sheet1: 145 Indonesian taxpayers ("Responden 1".."Responden 145") on the
#   e-Bupot 21/26 withholding-tax e-filing system, items coded by UTAUT construct. No codebook or anchors; every
#   response is within 1-5, so 1-5 (five-point).
# Tables, item = the deposit's code, construct names read from the standard UTAUT2 abbreviations the file uses:
#   _performance_expectancy (PE1-4), _effort_expectancy (EE1-3), _social_influence (SI1-2), _hedonic_motivation
#   (HM1-2), _habit (HB1-2), _facilitating_conditions (FC1-3), _behavioral_intention (BI1-3), _use_behavior (UB1-2).
# Covariates: none in the file.
# Screens: no timestamp column; 11 rows repeat another row's full item pattern (14 rows involved), all
#   straightline or all-5s-but-one, read as respondents rather than copies and kept. Pinned below.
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
URL = 'https://zenodo.org/api/records/17015462/files/Dataset%20eBupot%20UTAUT3.xlsx/content'
N_ROWS = 145
EXPECTED_DUP_ROWS = 11
ID_COL = 'Responden'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'marsintauli_2025_performance_expectancy': ['PE1', 'PE2', 'PE3', 'PE4'],
 'marsintauli_2025_effort_expectancy': ['EE1', 'EE2', 'EE3'],
 'marsintauli_2025_social_influence': ['SI1', 'SI2'],
 'marsintauli_2025_hedonic_motivation': ['HM1', 'HM2'],
 'marsintauli_2025_habit': ['HB1', 'HB2'],
 'marsintauli_2025_facilitating_conditions': ['FC1', 'FC2', 'FC3'],
 'marsintauli_2025_behavioral_intention': ['BI1', 'BI2', 'BI3'],
 'marsintauli_2025_use_behavior': ['UB1', 'UB2']}
# (lo, hi) response range per table
RANGES = {'marsintauli_2025_performance_expectancy': (1, 5),
 'marsintauli_2025_effort_expectancy': (1, 5),
 'marsintauli_2025_social_influence': (1, 5),
 'marsintauli_2025_hedonic_motivation': (1, 5),
 'marsintauli_2025_habit': (1, 5),
 'marsintauli_2025_facilitating_conditions': (1, 5),
 'marsintauli_2025_behavioral_intention': (1, 5),
 'marsintauli_2025_use_behavior': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    assert d["Responden"].str.fullmatch(r"Responden \d+").all()
    d["Responden"] = d["Responden"].str.extract(r"(\d+)")[0].astype(int)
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
