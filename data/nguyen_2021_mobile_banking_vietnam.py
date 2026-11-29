#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/jxggw8v8zc
# DOI: 10.17632/jxggw8v8zc (data)
#   Nguyen MS (2021). Intention and recommendation to use mobile banking apps - Ho Chi Minh City, Vietnam [Data set].
#   Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: "Dataset_Mobile banking apps_Vietnam.xlsx", sheet Dataset: 314 mobile banking app users in Ho Chi Minh City.
#   The workbook's Codebook sheet gives every item's English wording, its construct, and the five-point anchors
#   (1 = strongly disagree ... 5 = strongly agree), and the codes of every demographic. The same author deposited the
#   identical file again as Mendeley b2cx644vhx; that copy is not built.
# Tables nguyen_2021_mbank_<construct>, item = the deposit's code, constructs as the Codebook names them: _social_image (SI1-3),
#   _perceived_ease_of_use (PEOU1-3), _perceived_usefulness (PU1-3), _attitude (ATT1-3), _perceived_trust (TRU1-3),
#   _perceived_risk (PR1-3), _innovativeness (INNO1-3), _intention_to_use (IU1-3), _recommendation (RECOM1-3).
# Covariates (Codebook labels): cov_gender, cov_age_group, cov_education, cov_occupation, cov_last_use,
#   cov_use_frequency, cov_main_activity, cov_device, cov_manufacturer, cov_os.
# Screens: no timestamp column. Two rows repeat an earlier row in every column but ID (ID 149 = 91, ID 136 = 8),
#   both varied 37-column patterns, read as repeat submissions: the later copy is dropped (asserted below), leaving 312.
# PII: none.
# Item text: available in the Codebook sheet (English stems + anchors); not shipped this batch.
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
URL = 'https://data.mendeley.com/public-files/datasets/jxggw8v8zc/files/291df77e-68a2-4932-b9a6-2512d0d90dbf/file_downloaded'
N_ROWS = 314
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
WAVE_COL = None
COVS = {'Activities': 'cov_main_activity',
 'Age': 'cov_age_group',
 'Device': 'cov_device',
 'Education': 'cov_education',
 'Frequency': 'cov_use_frequency',
 'Gender': 'cov_gender',
 'Manufacturer': 'cov_manufacturer',
 'Occupation': 'cov_occupation',
 'Operating': 'cov_os',
 'Used': 'cov_last_use'}
COV_MAPS = {'cov_age_group': {1: 'under_18', 2: '18_30', 3: '31_40', 4: '41_50', 5: 'over_50'},
 'cov_device': {1: 'smartphone', 2: 'tablet', 3: 'other'},
 'cov_education': {1: 'less_than_high_school',
                   2: 'high_school',
                   3: 'college',
                   4: 'university',
                   5: 'postgraduate'},
 'cov_gender': {1: 'male', 2: 'female', 3: 'other'},
 'cov_last_use': {1: 'today',
                  2: '1_7_days_ago',
                  3: '1_2_weeks_ago',
                  4: '3_4_weeks_ago',
                  5: 'over_1_month_ago'},
 'cov_main_activity': {1: 'view_balance',
                       2: 'view_activity',
                       3: 'pay_bill',
                       4: 'transfer_money',
                       5: 'find_branch_atm',
                       6: 'check_rates',
                       7: 'view_other_services',
                       8: 'check_transaction',
                       9: 'other'},
 'cov_manufacturer': {1: 'samsung',
                      2: 'apple',
                      3: 'huawei',
                      4: 'bbk_oppo_vivo',
                      5: 'nokia',
                      6: 'xiaomi',
                      7: 'other'},
 'cov_occupation': {1: 'employed_full_time',
                    2: 'employed_part_time',
                    3: 'not_employed',
                    4: 'student',
                    5: 'self_employed',
                    6: 'other'},
 'cov_os': {1: 'android', 2: 'ios', 3: 'other'},
 'cov_use_frequency': {1: 'less_than_weekly',
                       2: 'about_weekly',
                       3: 'several_times_weekly',
                       4: 'about_daily',
                       5: 'several_times_daily'}}
BLOCKS = {'nguyen_2021_mbank_social_image': ['SI1', 'SI2', 'SI3'],
 'nguyen_2021_mbank_perceived_ease_of_use': ['PEOU1', 'PEOU2', 'PEOU3'],
 'nguyen_2021_mbank_perceived_usefulness': ['PU1', 'PU2', 'PU3'],
 'nguyen_2021_mbank_attitude': ['ATT1', 'ATT2', 'ATT3'],
 'nguyen_2021_mbank_perceived_trust': ['TRU1', 'TRU2', 'TRU3'],
 'nguyen_2021_mbank_perceived_risk': ['PR1', 'PR2', 'PR3'],
 'nguyen_2021_mbank_innovativeness': ['INNO1', 'INNO2', 'INNO3'],
 'nguyen_2021_mbank_intention_to_use': ['IU1', 'IU2', 'IU3'],
 'nguyen_2021_mbank_recommendation': ['RECOM1', 'RECOM2', 'RECOM3']}
# (lo, hi) response range per table
RANGES = {'nguyen_2021_mbank_social_image': (1, 5),
 'nguyen_2021_mbank_perceived_ease_of_use': (1, 5),
 'nguyen_2021_mbank_perceived_usefulness': (1, 5),
 'nguyen_2021_mbank_attitude': (1, 5),
 'nguyen_2021_mbank_perceived_trust': (1, 5),
 'nguyen_2021_mbank_perceived_risk': (1, 5),
 'nguyen_2021_mbank_innovativeness': (1, 5),
 'nguyen_2021_mbank_intention_to_use': (1, 5),
 'nguyen_2021_mbank_recommendation': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Dataset")
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    rep = d.drop(columns="ID").duplicated()
    assert sorted(d.loc[rep, "ID"]) == [136, 149], d.loc[rep, "ID"].tolist()
    return d[~rep].reset_index(drop=True)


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
