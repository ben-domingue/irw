#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35275537
# DOI: 10.6084/m9.figshare.35275537 (data)
#   Periasamy P, Suganthi V, Ganesan S (2026). Academic stress, academic self-efficacy and burnout among medical and allied
#   health students: De-identified survey dataset [Data set]. figshare.
# License: CC BY 4.0
# Data: TAPS_dataset_deidentified.csv, 859 health science students in Erode District, Tamil Nadu, India, July 2021.
#     periasamy_2026_academic_stress -- SSS01-32, 1 = not at all to 5 = very much.
#     periasamy_2026_mbiss -- MBI01-15, Maslach Burnout Inventory-Student Survey, 1-7 as answered.
#     periasamy_2026_self_efficacy -- ASE01-31 as answered, 1 = exactly true to 4 = exactly false, so on items 01-23 a
#       higher response means LOWER self-efficacy; items 24-31 are negatively worded. Not recoded.
# Covariates: course group, year, sex, age band, residence, sleep quality (1 very poor to 5 very good).
# PII: none; the authors removed dates, religion, income, health answers and free text.
# Item text: not shipped -- the stress and self-efficacy wording is in TAPS_Data_Supplementary_Tables.docx in the deposit;
#   the MBI-SS wording is Mind Garden's and is withheld by the authors.
# Screens: 5 repeated answer rows and 7 straight-lined rows over all item columns; pinned below.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://ndownloader.figshare.com/files/72438652"
N_ROWS = 859
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 7
BLOCKS = {
    "periasamy_2026_academic_stress": [
        "SSS01", "SSS02", "SSS03", "SSS04", "SSS05", "SSS06", "SSS07", "SSS08", "SSS09", "SSS10", "SSS11",
        "SSS12", "SSS13", "SSS14", "SSS15", "SSS16", "SSS17", "SSS18", "SSS19", "SSS20", "SSS21", "SSS22",
        "SSS23", "SSS24", "SSS25", "SSS26", "SSS27", "SSS28", "SSS29", "SSS30", "SSS31", "SSS32"],
    "periasamy_2026_mbiss": [
        "MBI01", "MBI02", "MBI03", "MBI04", "MBI05", "MBI06", "MBI07", "MBI08", "MBI09", "MBI10", "MBI11",
        "MBI12", "MBI13", "MBI14", "MBI15"],
    "periasamy_2026_self_efficacy": [
        "ASE01", "ASE02", "ASE03", "ASE04", "ASE05", "ASE06", "ASE07", "ASE08", "ASE09", "ASE10", "ASE11",
        "ASE12", "ASE13", "ASE14", "ASE15", "ASE16", "ASE17", "ASE18", "ASE19", "ASE20", "ASE21", "ASE22",
        "ASE23", "ASE24", "ASE25", "ASE26", "ASE27", "ASE28", "ASE29", "ASE30", "ASE31"],
}
PERMITTED = {
    "periasamy_2026_academic_stress": list(range(1, 6)),
    "periasamy_2026_mbiss": list(range(1, 8)),
    "periasamy_2026_self_efficacy": list(range(1, 5)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'course_group': ('cov_course_group', None),
    'year_of_study': ('cov_year_of_study', None),
    'sex': ('cov_sex', None),
    'age_band': ('cov_age_band', None),
    'residence': ('cov_residence', None),
    'sleep_quality_1to5': ('cov_sleep_quality', None),
}
NOT_CARRIED = {
    'study_overload': 'yes/no study-life question outside the three scales',
    'likes_online_classes': 'yes/no study-life question outside the three scales',
    'course_against_interest': 'yes/no study-life question outside the three scales',
    'motivated': 'yes/no study-life question outside the three scales',
    'thought_of_dropping_out': 'yes/no study-life question outside the three scales',
    'sufficient_leisure': 'yes/no study-life question outside the three scales',
    'regular_physical_activity': 'yes/no study-life question outside the three scales',
    'seeks_social_support_often': 'yes/no study-life question outside the three scales',
    'online_study_gt12h': 'yes/no study-life question outside the three scales',
    'id': 'row number',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_csv(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
