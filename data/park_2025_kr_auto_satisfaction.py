#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/OH8PKW
# DOI: 10.7910/DVN/OH8PKW (data)
#   Park S, Kim Y (2025). 2024 South Korean Overall Customer Satisfaction [Data set]. Harvard Dataverse.
# License: CC0 1.0 (Dataverse dataset licence)
# Data: "..._raw data.SAV" (Dataverse format=original), 21,626 South Korean car owners -- every third respondent of the
#   2024 Syndicated Automotive Consumer Study (Consumer Insight), per the record. The deposit's Codebook.xlsx
#   (index_Eng) gives every variable's question and value labels.
# Tables, item = the deposit's code: _kr_auto_satisfaction -- the six 1-10 evaluation items of question 18 (Codebook:
#   1 = Very bad / Not at all .. 10 = Very good / Very likely): Q180101 sales/dealership, Q180102 customer service,
#   Q180103 vehicle quality (overall evaluations of the manufacturer), Q180303 willingness to recommend the vehicle,
#   Q1804 intent to repurchase from the manufacturer, Q180401 intent to repurchase from the same dealer (asked only of
#   those giving 7-10 on Q1804; Q180303 likewise answered by a subset). Missing where not asked.
# Covariates (Codebook labels): cov_gender, cov_age (years; the Codebook labels SQ0502 "year of birth" but the file
#   holds ages 18-74), cov_marital, cov_car_condition (new / used), cov_fuel. Province (SQ06) dropped under the
#   geographic rule; the purchase-timing, household composition, income and vehicle-specification codes are not
#   carried.
# Screens: no timestamp; 13 rows repeat another in every column -- all-categorical 21-column rows in a 21,626-row
#   file, read as coincident respondents (no id column to compare). Pinned below.
# PII: none.
# Item text: Codebook.xlsx gives the questions in English (the Korean is the SAV labels); not shipped this batch.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/12100296?format=original'
N_ROWS = 21626
EXPECTED_DUP_ROWS = 13
ID_COL = None
WAVE_COL = None
COVS = {'DQ02': 'cov_marital',
 'Q010101': 'cov_car_condition',
 'Q0119': 'cov_fuel',
 'SQ04': 'cov_gender',
 'SQ0502': 'cov_age'}
COV_MAPS = {'cov_car_condition': {1: 'new', 2: 'used'},
 'cov_fuel': {1: 'gasoline', 2: 'lpg', 3: 'diesel', 4: 'hybrid', 5: 'electric', 6: 'hydrogen'},
 'cov_gender': {1: 'male', 2: 'female'},
 'cov_marital': {1: 'single', 2: 'married', 97: 'other'}}
BLOCKS = {'park_2025_kr_auto_satisfaction': ['Q180101', 'Q180102', 'Q180103', 'Q180303', 'Q1804', 'Q180401']}
# (lo, hi) response range per table
RANGES = {'park_2025_kr_auto_satisfaction': (1, 10)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'DQ04': 'vehicle / household code, not a scale item',
 'DQ08': 'vehicle / household code, not a scale item',
 'DQ0801': 'vehicle / household code, not a scale item',
 'Q01010201': 'vehicle / household code, not a scale item',
 'Q0117': 'vehicle / household code, not a scale item',
 'Q01190100': 'vehicle / household code, not a scale item',
 'Q0120': 'vehicle / household code, not a scale item',
 'Q012001': 'vehicle / household code, not a scale item',
 'SQ03': 'vehicle / household code, not a scale item',
 'SQ06': 'province, geographic, dropped by rule'}

def load(content):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content)
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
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
