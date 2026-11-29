#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/16942092 (PLOS ONE S2 Data)
# DOI: 10.1371/journal.pone.0259003 (paper); 10.6084/m9.figshare.16942092 (data)
#   Youhasan P, Chen Y, Lyndon M, Henning MA (2021). Assess the feasibility of flipped classroom pedagogy in
#   undergraduate nursing education in Sri Lanka: A mixed-methods study. PLOS ONE 16(11): e0259003.
# License: CC BY 4.0 (figshare record / PLOS ONE)
# Data: pone.0259003.s002.xlsx, Sheet1: 355 Sri Lankan undergraduate nursing students, the 20 readiness items retained
#   in the paper (Q1..Q35, numbered as in the questionnaire), 1-5, and the depositor's four readiness means
#   (Tech_Read, Envir_Read, Person_Read, Peadgogi_Read). Each mean equals exactly the mean of one item set (asserted
#   below), which gives the four tables.
# Tables, item = the deposit's code: _technological_readiness (Q6, Q8, Q9, Q11, Q12, Q14, Q15), _environmental_
#   readiness (Q20, Q21, Q23-Q25), _personal_readiness (Q1-Q3, Q17, Q19), _pedagogical_readiness (Q29, Q34, Q35).
# Covariates: cov_age (years), cov_academic_year (1-4). University and Gender are unlabelled codes: not carried.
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
URL = 'https://ndownloader.figshare.com/files/31346076'
N_ROWS = 355
EXPECTED_DUP_ROWS = 0
ID_COL = 'S.No'
WAVE_COL = None
COVS = {'Academic_Year': 'cov_academic_year', 'Age': 'cov_age'}
COV_MAPS = {}
BLOCKS = {'youhasan_2021_technological_readiness': ['Q6', 'Q8', 'Q9', 'Q11', 'Q12', 'Q14', 'Q15'],
 'youhasan_2021_environmental_readiness': ['Q20', 'Q21', 'Q23', 'Q24', 'Q25'],
 'youhasan_2021_personal_readiness': ['Q1', 'Q2', 'Q3', 'Q17', 'Q19'],
 'youhasan_2021_pedagogical_readiness': ['Q29', 'Q34', 'Q35']}
# (lo, hi) response range per table
RANGES = {'youhasan_2021_technological_readiness': (1, 5),
 'youhasan_2021_environmental_readiness': (1, 5),
 'youhasan_2021_personal_readiness': (1, 5),
 'youhasan_2021_pedagogical_readiness': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Envir_Read': "depositor's composite / unlabelled code",
 'Gender': "depositor's composite / unlabelled code",
 'Peadgogi_Read': "depositor's composite / unlabelled code",
 'Person_Read': "depositor's composite / unlabelled code",
 'Tech_Read': "depositor's composite / unlabelled code",
 'University': "depositor's composite / unlabelled code"}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.dropna(how="all").reset_index(drop=True)
    return d


def prep(d):
    sets = {"Tech_Read": ["Q6", "Q8", "Q9", "Q11", "Q12", "Q14", "Q15"], "Envir_Read": ["Q20", "Q21", "Q23", "Q24", "Q25"],
            "Person_Read": ["Q1", "Q2", "Q3", "Q17", "Q19"], "Peadgogi_Read": ["Q29", "Q34", "Q35"]}
    for k, cs in sets.items():
        assert (d[cs].mean(axis=1) - d[k]).abs().max() < 1e-6, k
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
