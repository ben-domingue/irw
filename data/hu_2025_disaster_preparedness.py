#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30178360.v1
# DOI: 10.6084/m9.figshare.30178360.v1 (data)
#   He Q, Hu Y (2025). README for Dataset Disaster Preparedness among Physicians in Southwestern China [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30178360.v1
# License: CC BY 4.0 (figshare record)
# Data: 'disaster survey data .xlsx', Sheet1: 760 respondents, then summary rows (dropped). Variable-Codebook.docx gives
#   the codes and both 1-5 scales; column headers carry the English item wording. Not carried: prefecture (geographic),
#   education (data codes 1-5 and 7 against codebook 1-6), ethnicity, age band, service length, marital status, work type and income (codes without labels in the codebook),
#   unit-level plan / team questions, and all totals.
# Covariates: gender, hospital grade, hospital type, department, professional title, disaster training at school /
#   at work, on-site relief experience, emergency-drill experience.
# Screens: 83 of 760 respondents give one value on all 97 items. 7 whole-row duplicates over items + covariates: six
#   are uniform (all 3 or all 5) patterns, one is an adjacent pair (rows 80/81) with an identical varied pattern; kept, pinned.
# PII: prefecture column dropped (geographic).
# Item text: not shipped -- cheap later: the sheet headers carry the English item wording (questionnaire .pdf also in the deposit).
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
URL = 'https://ndownloader.figshare.com/files/58131475'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 760
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 7
ID_COL = None
COVS = {'gender': 'cov_gender',
 'hgrade': 'cov_hospital_grade',
 'htype': 'cov_hospital_type',
 'dept': 'cov_department',
 'title': 'cov_title',
 'train_school': 'cov_training_school',
 'train_work': 'cov_training_work',
 'relief': 'cov_onsite_relief',
 'drill': 'cov_emergency_drill'}
COV_MAPS = {'cov_gender': {1.0: 'male', 2.0: 'female'},
 'cov_hospital_grade': {1.0: 'tertiary_a',
                        2.0: 'tertiary_b',
                        3.0: 'tertiary',
                        4.0: 'secondary_a',
                        5.0: 'secondary_b',
                        6.0: 'secondary',
                        7.0: 'primary',
                        8.0: 'other'},
 'cov_hospital_type': {1.0: 'local_general_public',
                       2.0: 'local_specialized_public',
                       3.0: 'private',
                       4.0: 'workers',
                       5.0: 'township_health_center',
                       6.0: 'community',
                       7.0: 'village_medical_room',
                       8.0: 'other'},
 'cov_department': {1.0: 'prehospital_emergency',
                    2.0: 'emergency',
                    3.0: 'outpatient',
                    4.0: 'critical_care',
                    5.0: 'internal_medicine',
                    6.0: 'surgery',
                    7.0: 'gynecology',
                    8.0: 'obstetrics',
                    9.0: 'pediatrics',
                    10.0: 'other'},
 'cov_title': {1.0: 'junior', 2.0: 'intermediate', 3.0: 'associate_senior', 4.0: 'senior'},
 'cov_training_school': {1.0: 'yes', 2.0: 'no'},
 'cov_training_work': {1.0: 'yes', 2.0: 'no'},
 'cov_onsite_relief': {1.0: 'yes', 2.0: 'no'},
 'cov_emergency_drill': {1.0: 'yes', 2.0: 'no'}}
RENAME = {}
BLOCKS = {'hu_2025_disaster_capability': ['cap01',
                                 'cap02',
                                 'cap03',
                                 'cap04',
                                 'cap05',
                                 'cap06',
                                 'cap07',
                                 'cap08',
                                 'cap09',
                                 'cap10',
                                 'cap11',
                                 'cap12',
                                 'cap13',
                                 'cap14',
                                 'cap15',
                                 'cap16',
                                 'cap17',
                                 'cap18',
                                 'cap19',
                                 'cap20',
                                 'cap21',
                                 'cap22',
                                 'cap23',
                                 'cap24',
                                 'cap25',
                                 'cap26',
                                 'cap27',
                                 'cap28',
                                 'cap29',
                                 'cap30',
                                 'cap31',
                                 'cap32',
                                 'cap33',
                                 'cap34',
                                 'cap35',
                                 'cap36',
                                 'cap37',
                                 'cap38',
                                 'cap39',
                                 'cap40',
                                 'cap41',
                                 'cap42',
                                 'cap43',
                                 'cap44',
                                 'cap45',
                                 'cap46'],
 'hu_2025_disaster_need_first_aid_tech': ['need_fat01',
                                          'need_fat02',
                                          'need_fat03',
                                          'need_fat04',
                                          'need_fat05',
                                          'need_fat06',
                                          'need_fat07',
                                          'need_fat08',
                                          'need_fat09',
                                          'need_fat10',
                                          'need_fat11',
                                          'need_fat12',
                                          'need_fat13',
                                          'need_fat14',
                                          'need_fat15',
                                          'need_fat16'],
 'hu_2025_disaster_need_first_aid_know': ['need_fak01',
                                          'need_fak02',
                                          'need_fak03',
                                          'need_fak04',
                                          'need_fak05',
                                          'need_fak06',
                                          'need_fak07',
                                          'need_fak08',
                                          'need_fak09',
                                          'need_fak10'],
 'hu_2025_disaster_need_rescue_tech': ['need_tec01',
                                       'need_tec02',
                                       'need_tec03',
                                       'need_tec04',
                                       'need_tec05',
                                       'need_tec06',
                                       'need_tec07',
                                       'need_tec08',
                                       'need_tec09'],
 'hu_2025_disaster_need_rescue_know': ['need_kno01',
                                       'need_kno02',
                                       'need_kno03',
                                       'need_kno04',
                                       'need_kno05',
                                       'need_kno06',
                                       'need_kno07',
                                       'need_kno08',
                                       'need_kno09',
                                       'need_kno10',
                                       'need_kno11',
                                       'need_kno12',
                                       'need_kno13',
                                       'need_kno14',
                                       'need_kno15',
                                       'need_kno16']}
# (lo, hi) response range per table
RANGES = {'hu_2025_disaster_capability': (1, 5),
 'hu_2025_disaster_need_first_aid_tech': (1, 5),
 'hu_2025_disaster_need_first_aid_know': (1, 5),
 'hu_2025_disaster_need_rescue_tech': (1, 5),
 'hu_2025_disaster_need_rescue_know': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


CAP, FAT, FAK, TEC, KNO = ['cap01', 'cap02', 'cap03', 'cap04', 'cap05', 'cap06', 'cap07', 'cap08', 'cap09', 'cap10', 'cap11', 'cap12', 'cap13', 'cap14', 'cap15', 'cap16', 'cap17', 'cap18', 'cap19', 'cap20', 'cap21', 'cap22', 'cap23', 'cap24', 'cap25', 'cap26', 'cap27', 'cap28', 'cap29', 'cap30', 'cap31', 'cap32', 'cap33', 'cap34', 'cap35', 'cap36', 'cap37', 'cap38', 'cap39', 'cap40', 'cap41', 'cap42', 'cap43', 'cap44', 'cap45', 'cap46'], ['need_fat01', 'need_fat02', 'need_fat03', 'need_fat04', 'need_fat05', 'need_fat06', 'need_fat07', 'need_fat08', 'need_fat09', 'need_fat10', 'need_fat11', 'need_fat12', 'need_fat13', 'need_fat14', 'need_fat15', 'need_fat16'], ['need_fak01', 'need_fak02', 'need_fak03', 'need_fak04', 'need_fak05', 'need_fak06', 'need_fak07', 'need_fak08', 'need_fak09', 'need_fak10'], ['need_tec01', 'need_tec02', 'need_tec03', 'need_tec04', 'need_tec05', 'need_tec06', 'need_tec07', 'need_tec08', 'need_tec09'], ['need_kno01', 'need_kno02', 'need_kno03', 'need_kno04', 'need_kno05', 'need_kno06', 'need_kno07', 'need_kno08', 'need_kno09', 'need_kno10', 'need_kno11', 'need_kno12', 'need_kno13', 'need_kno14', 'need_kno15', 'need_kno16']


def prep(d):
    """Rows below the 760 respondents hold summary statistics (fractional); kept rows are those with a prefecture code.
    Item columns are renamed by position: 19-64 capability Q1-46, 66-81, 83-92, 94-102, 104-119 the four training-need
    blocks (65, 82, 93, 103, 120-122 are totals). Prefecture (column 0) is geographic and dropped."""
    d = d[d.iloc[:, 0].notna()].reset_index(drop=True)
    c = list(d.columns)
    ren = dict(zip(c[19:65], CAP)); ren.update(zip(c[66:82], FAT)); ren.update(zip(c[83:93], FAK))
    ren.update(zip(c[94:103], TEC)); ren.update(zip(c[104:120], KNO))
    ren.update({c[1]: "hgrade", c[2]: "htype", c[3]: "dept", c[4]: "gender", c[10]: "title",
                c[13]: "train_school", c[14]: "train_work", c[15]: "relief", c[16]: "drill"})
    keep = ["hgrade", "htype", "dept", "gender", "title", "train_school", "train_work", "relief", "drill"] + CAP + FAT + FAK + TEC + KNO
    return d.rename(columns=ren)[keep]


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
