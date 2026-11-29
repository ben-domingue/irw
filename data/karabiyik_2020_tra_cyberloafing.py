#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/12284126
# DOI: 10.6084/m9.figshare.12284126 (data)
#   Karabiyik C (2020). Data TRA Cyberloafing.sav [Data set]. figshare.
# License: CC0 (figshare record)
# Data: "Data TRA Cyberloafing.sav": 214 Turkish university students (ages 18-25; ID runs to 243 after the depositor's
#   outlier removal, MAH_* columns), a theory-of-reasoned-action battery on cyberloafing. Column names name each scale:
#   Cyberloafing1-13 (1-5), Descriptive_Norms_CM1-3 / _Ins1-3 (classmates / instructors, 1-6), Prescriptive_Norms
#   _CM1-3 / _Ins1-3 (1-5), Cyberloafing_attitudes1-4 (1-7), Behavioral_intentions1-6 (1-5). The .sav has no labels.
# Tables, item = the deposit's column name: _cyberloafing, _descriptive_norms (classmates and instructors together),
#   _prescriptive_norms (likewise), _attitudes, _intentions. Totals and Mahalanobis columns are not carried.
# Covariates: cov_gender_code (0/1 unlabelled), cov_age (years).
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
URL = 'https://ndownloader.figshare.com/files/22639022'
N_ROWS = 214
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
WAVE_COL = None
COVS = {'Age': 'cov_age', 'Gender': 'cov_gender_code'}
COV_MAPS = {}
BLOCKS = {'karabiyik_2020_cyberloafing': ['Cyberloafing1',
                                 'Cyberloafing2',
                                 'Cyberloafing3',
                                 'Cyberloafing4',
                                 'Cyberloafing5',
                                 'Cyberloafing6',
                                 'Cyberloafing7',
                                 'Cyberloafing8',
                                 'Cyberloafing9',
                                 'Cyberloafing10',
                                 'Cyberloafing11',
                                 'Cyberloafing12',
                                 'Cyberloafing13'],
 'karabiyik_2020_descriptive_norms': ['Descriptive_Norms_CM1',
                                      'Descriptive_Norms_CM2',
                                      'Descriptive_Norms_CM3',
                                      'Descriptive_Norms_Ins1',
                                      'Descriptive_Norms_Ins2',
                                      'Descriptive_Norms_Ins3'],
 'karabiyik_2020_prescriptive_norms': ['Prescriptive_Norms_CM1',
                                       'Prescriptive_Norms_CM2',
                                       'Prescriptive_Norms_CM3',
                                       'Prescriptive_Norms_Ins1',
                                       'Prescriptive_Norms_Ins2',
                                       'Prescriptive_Norms_Ins3'],
 'karabiyik_2020_attitudes': ['Cyberloafing_attitudes1',
                              'Cyberloafing_attitudes2',
                              'Cyberloafing_attitudes3',
                              'Cyberloafing_attitudes4'],
 'karabiyik_2020_intentions': ['Behavioral_intentions1',
                               'Behavioral_intentions2',
                               'Behavioral_intentions3',
                               'Behavioral_intentions4',
                               'Behavioral_intentions5',
                               'Behavioral_intentions6']}
# (lo, hi) response range per table
RANGES = {'karabiyik_2020_cyberloafing': (1, 5),
 'karabiyik_2020_descriptive_norms': (1, 6),
 'karabiyik_2020_prescriptive_norms': (1, 5),
 'karabiyik_2020_attitudes': (1, 7),
 'karabiyik_2020_intentions': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Attitudes': "depositor's total / outlier statistic",
 'Cyberloafing': "depositor's total / outlier statistic",
 'DN_classmates': "depositor's total / outlier statistic",
 'DN_teachers': "depositor's total / outlier statistic",
 'Intention': "depositor's total / outlier statistic",
 'MAH_1': "depositor's total / outlier statistic",
 'MAH_2': "depositor's total / outlier statistic",
 'MAH_3': "depositor's total / outlier statistic",
 'MAH_4': "depositor's total / outlier statistic",
 'PN_classmates': "depositor's total / outlier statistic",
 'PN_teachers': "depositor's total / outlier statistic",
 'Probability_MD': "depositor's total / outlier statistic"}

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
