#!/usr/bin/env python3
# Source: https://zenodo.org/records/16416115
# DOI: 10.5281/zenodo.16416115 (data)
#   Anonymous (2025). Well-being at the Frontlines: Leadership Strategies for Building Up Strong Resources Among Emergency Responders: Online Supplement [Data set]. Zenodo. https://doi.org/10.5281/zenodo.16416115
# License: CC BY 4.0 (Zenodo record)
# Data: rawData_Study2.csv (semicolon-separated), 459 subordinate respondents; STUDY2_Codebook.xlsx gives every item in German and English
#   with its response scale. Demands were answered on a slider stored 1-7; resources, safety behaviour and leader
#   behaviour 1 does not apply at all - 7; work engagement 1 never - 7; exhaustion 1-4.
# Covariates: organization (fire service / THW), age, gender, education level (1-5), form of engagement, years of operational
#   experience, holds a leader position.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: STUDY2_Codebook.xlsx gives German and English wording for every item.
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/16416115/files/rawData_Study2.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 459
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'org': 'cov_organization',
 'age': 'cov_age',
 'gender': 'cov_gender',
 'education': 'cov_education',
 'form': 'cov_engagement',
 'experience': 'cov_years_experience',
 'lposition': 'cov_leader'}
COV_MAPS = {'cov_organization': {1: 'fire_service', 2: 'thw'},
 'cov_gender': {1: 'male', 2: 'female'},
 'cov_engagement': {1: 'voluntary', 2: 'full_time', 3: 'other'},
 'cov_leader': {1: 'no', 2: 'yes'}}
RENAME = {}
BLOCKS = {'fireservice_2025_demand_emotional': ['Bpsych01', 'Bpsych02', 'Bpsych03'],
 'fireservice_2025_demand_physical': ['Bbed01', 'Bbed02', 'Bbed03'],
 'fireservice_2025_demand_time': ['Bzeit01', 'Bzeit02', 'Bzeit03'],
 'fireservice_2025_demand_structural': ['Bstruk02', 'Bstruk03', 'Bstruk04'],
 'fireservice_2025_demand_interpersonal': ['Binter01', 'Binter02', 'Binter03'],
 'fireservice_2025_res_team': ['Rteam01', 'Rteam02', 'Rteam03', 'Rteam04'],
 'fireservice_2025_res_development': ['Rentw01', 'Rentw02', 'Rentw03'],
 'fireservice_2025_res_meaning': ['Rsinn01', 'Rsinn02', 'Rsinn03'],
 'fireservice_2025_res_safety_climate': ['Rregen01', 'Rregen02', 'Rregen03'],
 'fireservice_2025_res_leader_relation': ['Rfk01', 'Rfk02', 'Rfk03'],
 'fireservice_2025_res_organization': ['Rorg02', 'Rorg03', 'Rorg04'],
 'fireservice_2025_uwes': ['V101', 'V102', 'V106', 'DE02', 'DE03', 'DE04', 'AB03', 'AB04', 'AB05'],
 'fireservice_2025_olbi_exhaustion': ['EX1', 'EX2', 'EX3r', 'EX4', 'EX5r', 'EX6', 'EX8r'],
 'fireservice_2025_safety_behavior': ['SC01', 'SC03', 'SP02', 'SP03'],
 'fireservice_2025_leader_problem_solving': ['A06', 'A08', 'A21', 'A23', 'A24'],
 'fireservice_2025_leader_directive': ['D01', 'D03', 'D05', 'D07', 'D12'],
 'fireservice_2025_leader_caring': ['F02', 'F10', 'F14', 'F17', 'F20'],
 'fireservice_2025_leader_group_serving': ['G01', 'G03', 'G08', 'G12', 'G14'],
 'fireservice_2025_leader_developing': ['E04', 'E05', 'E13', 'E14', 'E15', 'E17']}
# (lo, hi) response range per table
RANGES = {'fireservice_2025_demand_emotional': (1, 7),
 'fireservice_2025_demand_physical': (1, 7),
 'fireservice_2025_demand_time': (1, 7),
 'fireservice_2025_demand_structural': (1, 7),
 'fireservice_2025_demand_interpersonal': (1, 7),
 'fireservice_2025_res_team': (1, 7),
 'fireservice_2025_res_development': (1, 7),
 'fireservice_2025_res_meaning': (1, 7),
 'fireservice_2025_res_safety_climate': (1, 7),
 'fireservice_2025_res_leader_relation': (1, 7),
 'fireservice_2025_res_organization': (1, 7),
 'fireservice_2025_uwes': (1, 7),
 'fireservice_2025_olbi_exhaustion': (1, 4),
 'fireservice_2025_safety_behavior': (1, 7),
 'fireservice_2025_leader_problem_solving': (1, 7),
 'fireservice_2025_leader_directive': (1, 7),
 'fireservice_2025_leader_caring': (1, 7),
 'fireservice_2025_leader_group_serving': (1, 7),
 'fireservice_2025_leader_developing': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'time_fk_items.1': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'V101fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'V102fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'V106fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'DE02fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'DE03fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'DE04fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'AB03fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'AB04fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'AB05fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesk1': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesk2': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesk3r': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesp1': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesp2r': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesp3r': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Gesallg': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'SC01fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'SC03fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'SP02fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'SP03fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'L01fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'L03fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'L04fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'ZUF01fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'COM02fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'seriousfk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'serious2fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Consent2fk': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'time_fk_items': 'leader-version rating of the respondent (about 90 leaders), not carried',
 'Unnamed: 0': 'row number',
 'organization': 'text copy of org',
 'time_foll_dem': 'section timing',
 'time_foll_items': 'section timing',
 'active': 'screen-in (constant)',
 'lposition2': 'leader rank, asked of leaders only',
 'leaders': 'single item',
 'operations': 'count',
 'ees': 'count of extreme events',
 'ausland': 'single yes/no',
 'pandemie': 'single yes/no',
 'hochw': 'single yes/no',
 'gross': 'height',
 'gewicht': 'weight',
 'AL1': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'AL2': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'AL3': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'AL4': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'AL5': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'AL6': 'PHQ alcohol module, branched yes/no; not used by the authors, not carried',
 'PT1': 'PC-PTSD-5, branched yes/no screen, not carried',
 'PT2': 'PC-PTSD-5, branched yes/no screen, not carried',
 'PT3': 'PC-PTSD-5, branched yes/no screen, not carried',
 'PT4': 'PC-PTSD-5, branched yes/no screen, not carried',
 'PT5': 'PC-PTSD-5, branched yes/no screen, not carried',
 'PT6': 'PC-PTSD-5, branched yes/no screen, not carried',
 'feedback': 'feedback request',
 'L03': 'single item',
 'L04': 'single item',
 'ZUF01': 'single item',
 'COM02': 'single item',
 'serious': 'seriousness check (constant)',
 'Consent2': 'consent (constant)',
 'weitergel': 'forwarded link to leader'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{'sep': ';'})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    return d


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
