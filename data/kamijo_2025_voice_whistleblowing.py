#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/MUB2YH
# DOI: 10.7910/DVN/MUB2YH (data)
#   Kamijo Y (2025). Replication Data for: Exploring the Escalation from Employee Voice to Whistleblowing [Data set].
#   Harvard Dataverse.
# License: CC0 1.0 (Dataverse dataset licence)
# Data: dat_all.csv: 1,984 Japanese respondents x 6 vignette rows each (11,904 rows); the vignette attributes vary by
#   row, Rate1-3 (0-10) are the per-vignette ratings, and every person-level answer repeats on all six. The
#   person-level scales are taken from each respondent's first row (asserted constant across the six). The vignette
#   experiment itself is routed to the conjoint ledger (data/conjoint/candidates.csv, todo), not built here. No codebook; the deposit's own composite columns define the scales.
# Tables, item = the deposit's code. Dark-triad items DT1-DT12 (1-5): the deposit's DT_M, DT_P and DT_N means equal
#   exactly the means of DT1/4/7/10, DT2/5/8/11 and DT3/6/9/12 (asserted below), so _machiavellianism,
#   _psychopathy and _narcissism follow those sets. FL items (1-6): the deposit's Fairness and Loyalty composites equal
#   exactly the means of FL11/FL12/FL21 and FL14/FL15/FL23 (asserted), so _fairness and _loyalty; FL13 and FL22 enter
#   neither composite and are not carried, since their construct is not stated.
# id: a row index over respondents; the Qualtrics response id (R_...) is a platform id and is not carried.
# Covariates: cov_sex (as labelled), cov_age_group (decade band). The vignette attributes and the per-vignette Rate1-3
#   ratings belong to the vignette experiment and are not carried here.
# Screens: no timestamp (Duration is seconds, min 56); no person-level whole-row duplicates.
# PII: none beyond the platform id.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/13269325'
N_ROWS = 1984
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Sex': 'cov_sex', 'age': 'cov_age_group'}
COV_MAPS = {'cov_age_group': {'20s': '20s', '30s': '30s', '40s': '40s', '50s': '50s'},
 'cov_sex': {'Man': 'man', 'No Answer': 'no_answer', 'Woman': 'woman'}}
BLOCKS = {'kamijo_2025_machiavellianism': ['DT1', 'DT4', 'DT7', 'DT10'],
 'kamijo_2025_psychopathy': ['DT2', 'DT5', 'DT8', 'DT11'],
 'kamijo_2025_narcissism': ['DT3', 'DT6', 'DT9', 'DT12'],
 'kamijo_2025_fairness': ['FL11', 'FL12', 'FL21'],
 'kamijo_2025_loyalty': ['FL14', 'FL15', 'FL23']}
# (lo, hi) response range per table
RANGES = {'kamijo_2025_machiavellianism': (1, 5),
 'kamijo_2025_psychopathy': (1, 5),
 'kamijo_2025_narcissism': (1, 5),
 'kamijo_2025_fairness': (1, 6),
 'kamijo_2025_loyalty': (1, 6)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'DT_M': 'vignette attribute / composite / undocumented',
 'DT_N': 'vignette attribute / composite / undocumented',
 'DT_P': 'vignette attribute / composite / undocumented',
 'Duration': 'vignette attribute / composite / undocumented',
 'FL13': 'in neither composite, construct not stated',
 'FL22': 'in neither composite, construct not stated',
 'Fairness': 'vignette attribute / composite / undocumented',
 'ID': 'Qualtrics response id, a platform id',
 'Loyalty': 'vignette attribute / composite / undocumented',
 'Rate1': 'vignette attribute / composite / undocumented',
 'Rate2': 'vignette attribute / composite / undocumented',
 'Rate3': 'vignette attribute / composite / undocumented',
 'Unnamed: 0': 'vignette attribute / composite / undocumented',
 'age2': 'vignette attribute / composite / undocumented',
 'boss': 'vignette attribute / composite / undocumented',
 'effect': 'vignette attribute / composite / undocumented',
 'involve': 'vignette attribute / composite / undocumented',
 'knowledge': 'vignette attribute / composite / undocumented',
 'performance': 'vignette attribute / composite / undocumented',
 'relation': 'vignette attribute / composite / undocumented',
 'sex2': 'vignette attribute / composite / undocumented',
 'wb': 'vignette attribute / composite / undocumented'}

def load(content):
    d = pd.read_csv(io.BytesIO(content))
    assert len(d) == 11904 and d["ID"].nunique() == 1984
    person = [c for c in d.columns if c.startswith(("DT", "FL")) or c in ("Sex", "age")]
    assert (d.groupby("ID")[person].nunique(dropna=False) <= 1).all().all(), "person-level answers vary"
    return d.groupby("ID", sort=False).first().reset_index()


def prep(d):
    for k, cs in {"DT_M": [1, 4, 7, 10], "DT_P": [2, 5, 8, 11], "DT_N": [3, 6, 9, 12]}.items():
        assert (d[[f"DT{i}" for i in cs]].mean(axis=1) - d[k]).abs().max() < 1e-9, k
    assert (d[["FL11", "FL12", "FL21"]].mean(axis=1) - d["Fairness"]).abs().max() < 1e-9
    assert (d[["FL14", "FL15", "FL23"]].mean(axis=1) - d["Loyalty"]).abs().max() < 1e-9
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
