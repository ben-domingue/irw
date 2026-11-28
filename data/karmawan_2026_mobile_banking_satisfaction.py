#!/usr/bin/env python3
# Source: https://zenodo.org/records/21252726
# DOI: 10.5281/zenodo.21252726 (data)
#   Karmawan IGM, Suhartono J, Mailangkay A (2026). Predicting Mobile Banking User Satisfaction with Orange Data Mining
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "dataset pakai.xlsx", Sheet1: 175 Indonesian mobile banking users, items PEOU1-5, DL1-5, PR1-5, SAT1-5, plus
#   the depositor's construct means (PEOU, DL, PR, SAT_score) and a two-class SAT_class label, both derived and not
#   carried. No codebook or anchors; every response is within 1-5, so 1-5.
# Tables, item = the deposit's code: _perceived_ease_of_use (PEOU), _perceived_risk (PR), _satisfaction (SAT), and _dl
#   (DL, not expanded in the deposit).
# Covariates: cov_gender, cov_age_group, cov_education (as labelled). UseFreq is empty in every row: not carried.
# Screens: no timestamp column; 10 rows repeat another row in every column but the id: five groups of
#   straightliners and one near-straight pair, none adjacent, read as respondents rather than copies. Pinned below.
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
URL = 'https://zenodo.org/api/records/21252726/files/dataset%20pakai.xlsx/content'
N_ROWS = 175
EXPECTED_DUP_ROWS = 10
ID_COL = 'Respondent_ID'
WAVE_COL = None
COVS = {'Age': 'cov_age_group', 'Education': 'cov_education', 'Gender': 'cov_gender'}
COV_MAPS = {'cov_age_group': {'20-30 yrs': '20_30', '31-40 yrs': '31_40', '<20 yrs': 'under_20', '>50 yrs': 'over_50'}}
BLOCKS = {'karmawan_2026_perceived_ease_of_use': ['PEOU1', 'PEOU2', 'PEOU3', 'PEOU4', 'PEOU5'],
 'karmawan_2026_dl': ['DL1', 'DL2', 'DL3', 'DL4', 'DL5'],
 'karmawan_2026_perceived_risk': ['PR1', 'PR2', 'PR3', 'PR4', 'PR5'],
 'karmawan_2026_satisfaction': ['SAT1', 'SAT2', 'SAT3', 'SAT4', 'SAT5']}
# (lo, hi) response range per table
RANGES = {'karmawan_2026_perceived_ease_of_use': (1, 5),
 'karmawan_2026_dl': (1, 5),
 'karmawan_2026_perceived_risk': (1, 5),
 'karmawan_2026_satisfaction': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'DL': "depositor's construct mean",
 'PEOU': "depositor's construct mean",
 'PR': "depositor's construct mean",
 'SAT_class': "depositor's derived class label",
 'SAT_score': "depositor's construct mean",
 'UseFreq': 'empty in every row'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    assert d["UseFreq"].isna().all()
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
