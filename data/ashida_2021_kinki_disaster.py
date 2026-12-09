#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/2d5tty7h66
# DOI: 10.17632/2d5tty7h66.1 (data)
#   Ashida R, Tzioutzios D, Cruz AM (2024). An online survey on subjective well-being, disaster risk perception, disaster preparedness actions in the Kinki region, Japan in December 2021 [Data set]. Mendeley Data. https://doi.org/10.17632/2d5tty7h66.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'SurveyDataset_KinkiRegion_202112.csv', 401 respondents; 'SurveyQuestions_KinkiRegion_202112.csv' gives the
#   English question and option wording for every column.
# Covariates: gender, age, occupation, marital status, has children.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: prefecture column dropped (geographic); the survey-company respondent ID is replaced by the row index.
# Item text: not shipped -- cheap later: the SurveyQuestions CSV carries the English wording of every item.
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
URL = 'https://data.mendeley.com/public-api/zip/2d5tty7h66/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'An online survey on subjective well-being, disaster risk perception, disaster preparedness actions in the Kinki region, Japan in December 2021/RyoAshida_SurveyDataset_KinkiRegion_202112.csv'
N_ROWS = 401
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'SEX': 'cov_gender', 'AGE': 'cov_age', 'JOB': 'cov_occupation', 'MAR': 'cov_marital', 'CHI': 'cov_has_children'}
COV_MAPS = {'cov_gender': {1: 'male', 2: 'female'},
 'cov_occupation': {1: 'civil_servant',
                    2: 'executive',
                    3: 'white_collar',
                    4: 'blue_collar',
                    5: 'other_employee',
                    6: 'self_employed',
                    7: 'freelance',
                    8: 'housework',
                    9: 'part_time',
                    10: 'student',
                    11: 'other'},
 'cov_marital': {1: 'single', 2: 'married'},
 'cov_has_children': {1: 'yes', 2: 'no'}}
RENAME = {}
BLOCKS = {'ashida_2021_kinki_swls': ['q4s1', 'q4s2', 'q4s3', 'q4s4', 'q4s5'],
 'ashida_2021_kinki_trust_gov': ['q5s1', 'q5s2', 'q5s3'],
 'ashida_2021_kinki_coping': ['q6s1', 'q6s2', 'q6s3', 'q6s4', 'q6s5', 'q6s6', 'q6s7'],
 'ashida_2021_kinki_likelihood': ['q7s1', 'q7s2', 'q7s3', 'q7s4', 'q7s5', 'q7s6', 'q7s7'],
 'ashida_2021_kinki_worry': ['q8s1', 'q8s2', 'q8s3', 'q8s4', 'q8s5', 'q8s6', 'q8s7'],
 'ashida_2021_kinki_damage': ['q9s1', 'q9s2', 'q9s3', 'q9s4', 'q9s5', 'q9s6', 'q9s7'],
 'ashida_2021_kinki_preparedness': ['q11s1',
                                    'q11s2',
                                    'q11s3',
                                    'q11s4',
                                    'q11s5',
                                    'q11s6',
                                    'q11s7',
                                    'q11s8',
                                    'q11s9',
                                    'q11s10',
                                    'q11s11',
                                    'q11s12',
                                    'q11s13',
                                    'q11s14',
                                    'q11s15']}
# (lo, hi) response range per table
RANGES = {'ashida_2021_kinki_swls': (1, 7),
 'ashida_2021_kinki_trust_gov': (1, 5),
 'ashida_2021_kinki_coping': (1, 5),
 'ashida_2021_kinki_likelihood': (1, 5),
 'ashida_2021_kinki_worry': (1, 5),
 'ashida_2021_kinki_damage': (1, 5),
 'ashida_2021_kinki_preparedness': (0, 1)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'MID': 'survey-company respondent ID (row index used)',
 'DAY': 'response timestamp',
 'GEN': 'age band (age carried)',
 'PRE': 'prefecture (geographic), dropped',
 'ARE': 'region, constant (Kinki)',
 'q1': 'single happiness item',
 'q2': 'single life-satisfaction item',
 'q3': 'single self-rated health item',
 'q10s1': 'count of past disaster experiences (not a scale)',
 'q10s2': 'count of past disaster experiences (not a scale)',
 'q10s3': 'count of past disaster experiences (not a scale)',
 'q10s4': 'count of past disaster experiences (not a scale)',
 'q10s5': 'count of past disaster experiences (not a scale)',
 'q10s6': 'count of past disaster experiences (not a scale)',
 'q10s7': 'count of past disaster experiences (not a scale)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """Q11 preparedness actions are coded 1 done / 2 not yet; recoded to 1 / 0."""
    for i in range(1, 16):
        d[f"q11s{i}"] = d[f"q11s{i}"].map({1: 1, 2: 0})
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
