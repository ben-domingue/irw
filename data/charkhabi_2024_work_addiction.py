#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpubh.2024.1352646.s002
# DOI: 10.3389/fpubh.2024.1352646.s002 (data); paper 10.3389/fpubh.2024.1352646
#   Charkhabi M, Firoozabadi A, Seidel L, Asgarabad MH, Paola FD, Dutheil F (2024). Data_Sheet_2_Work addiction risk, stress and well-being at work: testing the mediating role of sleep quality.xlsx [Data set]. figshare. https://doi.org/10.3389/fpubh.2024.1352646.s002
# License: CC BY 4.0 (figshare record)
# Data: Data_Sheet_2 ('Analyzed data_2024'), 187 rows (paper: 188 French employees). WART 1-4, HADS 0-3 (depression
#   even-numbered, anxiety odd-numbered items), CIUS 1-4, Karasek demand / control 1-4.
# Cleaning: one cell karasek_demand_q17 = 50 (every other value 1-4) set missing.
# Dropped: the Karasek social-support block. Its visual-analogue column (vas_social_support) holds 1-4 values
#   in most rows, and the items hold 33 / 50 in two rows, so the block's column alignment cannot be verified.
# Covariates: sex, age, education, occupation, work schedule (deposited codes), company seniority (years).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- codes only in the deposit.
import io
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

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/47147929'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 187
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'id'
COVS = {'sex': 'cov_sex',
 'age': 'cov_age',
 'education': 'cov_education',
 'occupation_num': 'cov_occupation',
 'work_schedule': 'cov_work_schedule',
 'seniority_in_the_company': 'cov_company_seniority'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'charkhabi_2024_wart': ['wart_q1',
                         'wart_q2',
                         'wart_q3',
                         'wart_q4',
                         'wart_q5',
                         'wart_q6',
                         'wart_q7',
                         'wart_q8',
                         'wart_q9',
                         'wart_q10',
                         'wart_q11',
                         'wart_q12',
                         'wart_q13',
                         'wart_q14',
                         'wart_q15',
                         'wart_q16',
                         'wart_q17',
                         'wart_q18',
                         'wart_q19',
                         'wart_q20',
                         'wart_q21',
                         'wart_q22',
                         'wart_q23',
                         'wart_q24',
                         'wart_q25'],
 'charkhabi_2024_hads_depression': ['hadd_q2', 'hadd_q4', 'hadd_q6', 'hadd_q8', 'hadd_q10', 'hadd_q12', 'hadd_q14'],
 'charkhabi_2024_hads_anxiety': ['hada_q1', 'hada_q3', 'hada_q5', 'hada_q7', 'hada_q9', 'hada_q11', 'hada_q13'],
 'charkhabi_2024_cius': ['cius_q1',
                         'cius_q2',
                         'cius_q3',
                         'cius_q4',
                         'cius_q5',
                         'cius_q6',
                         'cius_q7',
                         'cius_q8',
                         'cius_q9',
                         'cius_q10'],
 'charkhabi_2024_karasek_demand': ['karasek_demand_q10',
                                   'karasek_demand_q11',
                                   'karasek_demand_q12',
                                   'karasek_demand_q13',
                                   'karasek_demand_q14',
                                   'karasek_demand_q15',
                                   'karasek_demand_q16',
                                   'karasek_demand_q17',
                                   'karasek_demand_q18'],
 'charkhabi_2024_karasek_control': ['karasek_control_q1',
                                    'karasek_control_q2',
                                    'karasek_control_q3',
                                    'karasek_control_q4',
                                    'karasek_control_q5',
                                    'karasek_control_q6',
                                    'karasek_control_q7',
                                    'karasek_control_q8',
                                    'karasek_control_q9']}
# (lo, hi) response range per table
RANGES = {'charkhabi_2024_wart': (1, 4),
 'charkhabi_2024_hads_depression': (0, 3),
 'charkhabi_2024_hads_anxiety': (0, 3),
 'charkhabi_2024_cius': (1, 4),
 'charkhabi_2024_karasek_demand': (1, 4),
 'charkhabi_2024_karasek_control': (1, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'charkhabi_2024_karasek_demand': [50]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Analyzed data_2024', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


ITEMS = ['wart_q1', 'wart_q2', 'wart_q3', 'wart_q4', 'wart_q5', 'wart_q6', 'wart_q7', 'wart_q8', 'wart_q9', 'wart_q10', 'wart_q11', 'wart_q12', 'wart_q13', 'wart_q14', 'wart_q15', 'wart_q16', 'wart_q17', 'wart_q18', 'wart_q19', 'wart_q20', 'wart_q21', 'wart_q22', 'wart_q23', 'wart_q24', 'wart_q25', 'hadd_q2', 'hadd_q4', 'hadd_q6', 'hadd_q8', 'hadd_q10', 'hadd_q12', 'hadd_q14', 'hada_q1', 'hada_q3', 'hada_q5', 'hada_q7', 'hada_q9', 'hada_q11', 'hada_q13', 'cius_q1', 'cius_q2', 'cius_q3', 'cius_q4', 'cius_q5', 'cius_q6', 'cius_q7', 'cius_q8', 'cius_q9', 'cius_q10', 'karasek_demand_q10', 'karasek_demand_q11', 'karasek_demand_q12', 'karasek_demand_q13', 'karasek_demand_q14', 'karasek_demand_q15', 'karasek_demand_q16', 'karasek_demand_q17', 'karasek_demand_q18', 'karasek_control_q1', 'karasek_control_q2', 'karasek_control_q3', 'karasek_control_q4', 'karasek_control_q5', 'karasek_control_q6', 'karasek_control_q7', 'karasek_control_q8', 'karasek_control_q9']
KEEP = ["id", "sex", "age", "education", "occupation_num", "work_schedule", "seniority_in_the_company"]


def prep(d):
    """keeps the id, the covariates and the item columns only. Not carried: questionnaire dates and times, height,
    weight, BMI, visual-analogue single ratings, physical-activity and substance-use measures, pain-map columns,
    totals, dimension scores, thresholds and z-scores. The header 'hadaq7' is read as hada_q7."""
    d = d.rename(columns={"hadaq7": "hada_q7"})
    return d[KEEP + ITEMS]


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
