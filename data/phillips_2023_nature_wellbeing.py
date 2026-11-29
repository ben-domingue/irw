#!/usr/bin/env python3
# Source: https://zenodo.org/records/7576685
# DOI: 10.5281/zenodo.7576685 (data; Dryad mirror)
#   Phillips T, Wells N, Brown A, Tralins J, Bonter D (2023). Nature and well-being: The association of nature
#   engagement and well-being during the SARS-CoV-2 pandemic [Data set]. Zenodo.
# License: CC0 1.0 (Zenodo record metadata)
# Data: Covid_Well-being_FINAL_Dataset_DRYAD_12032022.csv, 3,282 US adults (Cornell Lab of Ornithology participants and
#   a national panel; GROUP). README.md is a full codebook: every item's wording, construct and anchors, and which
#   columns are reverse-coded copies (*_rev, *_rec) or composites (_tot/_mean/_avg), none of which are carried.
# Tables, item = the deposit's code, constructs and anchors from the README:
#   _nature_engagement (LNE_1-15, 0 = Never .. 4 = Almost daily; LNE_16 "Other" and its text not carried),
#   _nature_connection (CN_1-6, Nature Connection Index, 1-7 agree; the raw 1-7 answers, not the README's _rec
#   weighting), _loneliness (LON_1-6, revised UCLA 6-item, 1-4), _rumination (RUM_1-12, Rumination-Reflection
#   Questionnaire rumination items, 1-5), _k10 (K10_1-10, 1 = none of the time .. 5 = all of the time; the README
#   notes the authors reversed the original K10 option order), _pandemic_stress (PS_1-10, 1-5), _covid_health_exp
#   (PHI_1-7, yes = 1 / no = 0), _pandemic_emotional (PEI_1-20, Pandemic Emotional Impact scale with four added
#   reverse items, 0-4 as observed), _compliance (C_1-6, 1-5), _behavior_change (BEH_1-17, 1 = much less .. 5 = much
#   more). Every item is shipped as answered; the README's *_rev columns are not carried.
# Covariates: cov_group (clo / national_panel), cov_age (years; '.' = missing), cov_gender (README gen_rec: male /
#   female / trans_nonbinary / declined), cov_area (urban / small_city / suburban / rural / declined).
#   Not carried: State (geographic rule), the Lab-of-Ornithology-only items (LoO*), the filter item FQ, the L_O1-6
#   indicators, free-response text (FR_1, FR_2, LNE_16_TEXT, LoO*_TEXT), Qualtrics metadata (ResponseId, Progress,
#   durations, recaptcha score), and the employment / income / household / politics codes, whose labels the README
#   does not give in full.
# Screens: no whole-row duplicates; Qualtrics durations present, no timestamps.
# PII: none (county, zip, birth year and contact email were removed by the depositors, per the README).
# Item text: README.md gives every stem and the anchors; cheap to build later.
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
URL = 'https://zenodo.org/api/records/7576685/files/Covid_Well-being_FINAL_Dataset_DRYAD_12032022.csv/content'
N_ROWS = 3282
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
WAVE_COL = None
COVS = {'GROUP': 'cov_group', 'age': 'cov_age', 'area': 'cov_area', 'gen_rec': 'cov_gender'}
COV_MAPS = {'cov_area': {1: 'urban', 2: 'small_city', 3: 'suburban', 4: 'rural', 999: 'declined'},
 'cov_gender': {'1': 'male', '2': 'female', '3': 'trans_nonbinary', '999': 'declined'},
 'cov_group': {1: 'clo', 2: 'national_panel'}}
BLOCKS = {'phillips_2023_nature_engagement': ['LNE_1',
                                     'LNE_2',
                                     'LNE_3',
                                     'LNE_4',
                                     'LNE_5',
                                     'LNE_6',
                                     'LNE_7',
                                     'LNE_8',
                                     'LNE_9',
                                     'LNE_10',
                                     'LNE_11',
                                     'LNE_12',
                                     'LNE_13',
                                     'LNE_14',
                                     'LNE_15'],
 'phillips_2023_nature_connection': ['CN_1', 'CN_2', 'CN_3', 'CN_4', 'CN_5', 'CN_6'],
 'phillips_2023_loneliness': ['LON_1', 'LON_2', 'LON_3', 'LON_4', 'LON_5', 'LON_6'],
 'phillips_2023_rumination': ['RUM_1',
                              'RUM_2',
                              'RUM_3',
                              'RUM_4',
                              'RUM_5',
                              'RUM_6',
                              'RUM_7',
                              'RUM_8',
                              'RUM_9',
                              'RUM_10',
                              'RUM_11',
                              'RUM_12'],
 'phillips_2023_k10': ['K10_1',
                       'K10_2',
                       'K10_3',
                       'K10_4',
                       'K10_5',
                       'K10_6',
                       'K10_7',
                       'K10_8',
                       'K10_9',
                       'K10_10'],
 'phillips_2023_pandemic_stress': ['PS_1',
                                   'PS_2',
                                   'PS_3',
                                   'PS_4',
                                   'PS_5',
                                   'PS_6',
                                   'PS_7',
                                   'PS_8',
                                   'PS_9',
                                   'PS_10'],
 'phillips_2023_covid_health_exp': ['PHI_1', 'PHI_2', 'PHI_3', 'PHI_4', 'PHI_5', 'PHI_6', 'PHI_7'],
 'phillips_2023_pandemic_emotional': ['PEI_1',
                                      'PEI_2',
                                      'PEI_3',
                                      'PEI_4',
                                      'PEI_5',
                                      'PEI_6',
                                      'PEI_7',
                                      'PEI_8',
                                      'PEI_9',
                                      'PEI_10',
                                      'PEI_11',
                                      'PEI_12',
                                      'PEI_13',
                                      'PEI_14',
                                      'PEI_15',
                                      'PEI_16',
                                      'PEI_17',
                                      'PEI_18',
                                      'PEI_19',
                                      'PEI_20'],
 'phillips_2023_compliance': ['C_1', 'C_2', 'C_3', 'C_4', 'C_5', 'C_6'],
 'phillips_2023_behavior_change': ['BEH_1',
                                   'BEH_2',
                                   'BEH_3',
                                   'BEH_4',
                                   'BEH_5',
                                   'BEH_6',
                                   'BEH_7',
                                   'BEH_8',
                                   'BEH_9',
                                   'BEH_10',
                                   'BEH_11',
                                   'BEH_12',
                                   'BEH_13',
                                   'BEH_14',
                                   'BEH_15',
                                   'BEH_16',
                                   'BEH_17']}
# (lo, hi) response range per table
RANGES = {'phillips_2023_nature_engagement': (0, 4),
 'phillips_2023_nature_connection': (1, 7),
 'phillips_2023_loneliness': (1, 4),
 'phillips_2023_rumination': (1, 5),
 'phillips_2023_k10': (1, 5),
 'phillips_2023_pandemic_stress': (1, 5),
 'phillips_2023_covid_health_exp': (0, 1),
 'phillips_2023_pandemic_emotional': (0, 4),
 'phillips_2023_compliance': (1, 5),
 'phillips_2023_behavior_change': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'BEH_10_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'BEH_12_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'BEH_15_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'BEH_17_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'BEH_1_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'BEH_4_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_1_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_2_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_3_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_4_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_5_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_6_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'CN_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'C_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'C_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'ConsentQ': 'composite / reverse-coded copy / metadata / unlabelled code',
 'DistributionChannel': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Durationinminutes': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Durationinseconds': 'composite / reverse-coded copy / metadata / unlabelled code',
 'FQ': 'composite / reverse-coded copy / metadata / unlabelled code',
 'FR_1': 'composite / reverse-coded copy / metadata / unlabelled code',
 'FR_2': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Finished': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_10_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_1rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_2_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_3_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_4_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_5_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_6_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_7_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_8_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_9_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_Mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'K10_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_16': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_16_TEXT': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_Home': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_Passive.Media': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_Travel.Resource': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LNE_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LON_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LON_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O1': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O2': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O3': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O4': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O5': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_O6': 'composite / reverse-coded copy / metadata / unlabelled code',
 'L_OTotal': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.1': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.2': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.3': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.4': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.5': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.6': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO1.6_TEXT': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.1': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.2': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.3': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.4': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.5': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.6': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO2.6_TEXT': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO3': 'composite / reverse-coded copy / metadata / unlabelled code',
 'LoO4': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Nature_FQ': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_10_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_15_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_20_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_4_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_avg_16': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_sum16': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PEI_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PHI_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PHI_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_10_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_4_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_5_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_8_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'PS_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Progress': 'composite / reverse-coded copy / metadata / unlabelled code',
 'Q_RecaptchaScore': 'composite / reverse-coded copy / metadata / unlabelled code',
 'RUM_10_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'RUM_6_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'RUM_9_rev': 'composite / reverse-coded copy / metadata / unlabelled code',
 'RUM_mean': 'composite / reverse-coded copy / metadata / unlabelled code',
 'RUM_tot': 'composite / reverse-coded copy / metadata / unlabelled code',
 'ResponseId': 'composite / reverse-coded copy / metadata / unlabelled code',
 'State': 'geographic, dropped by rule',
 'UserLanguage': 'composite / reverse-coded copy / metadata / unlabelled code',
 'cntry': 'composite / reverse-coded copy / metadata / unlabelled code',
 'empl': 'composite / reverse-coded copy / metadata / unlabelled code',
 'gen': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hab': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hab_q': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld1': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld1_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld2': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld2_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld3': 'composite / reverse-coded copy / metadata / unlabelled code',
 'hshld3_rec': 'composite / reverse-coded copy / metadata / unlabelled code',
 'inc': 'composite / reverse-coded copy / metadata / unlabelled code',
 'pol': 'composite / reverse-coded copy / metadata / unlabelled code',
 'pol_conc': 'composite / reverse-coded copy / metadata / unlabelled code'}

def load(content):
    d = pd.read_csv(io.BytesIO(content), low_memory=False)
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    d = d.replace({".": None, " ": None})   # the README's missing code
    d["age"] = pd.to_numeric(d["age"], errors="raise")
    d["gen_rec"] = d["gen_rec"].map(lambda v: v if v is None or pd.isna(v) else str(int(float(v))))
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
