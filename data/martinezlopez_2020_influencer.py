#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/c638589bxx
# DOI: 10.17632/c638589bxx.1 (data)
#   Martinez-Lopez F, Anaya-Sanchez R, Esteban-Millat I, Torrez-Meruvia H, D'Alessandro S, Miles M (2020). Dataset for Influencer marketing: Brand control, commercial orientation and post credibility.  JMM (2020) [Data set]. Mendeley Data. https://doi.org/10.17632/c638589bxx.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'Influencers database_SEM.Eng.sav', 503 respondents, 1-7; SPSS variable labels carry the English item wording
#   and the condition, gender, education, occupation and income codes.
# Covariates: experimental condition (8 cells), gender, age, education, occupation.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: the SPSS variable labels hold the English item wording.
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
URL = 'https://data.mendeley.com/public-api/zip/c638589bxx/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Influencers database_SEM.Eng.sav'
N_ROWS = 503
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Treat': 'cov_condition',
 'Gender': 'cov_gender',
 'Age': 'cov_age',
 'Educ': 'cov_education',
 'Occup': 'cov_occupation'}
COV_MAPS = {'cov_condition': {1.0: 'celebrity_congruent',
                   2.0: 'celebrity_not_congruent',
                   3.0: 'control_commercial',
                   4.0: 'control_noncommercial',
                   5.0: 'not_celebrity_congruent',
                   6.0: 'not_celebrity_not_congruent',
                   7.0: 'no_control_commercial',
                   8.0: 'no_control_noncommercial'},
 'cov_gender': {1.0: 'male', 2.0: 'female', 3.0: 'other'},
 'cov_education': {4.0: 'vocational_or_baccalaureate', 5.0: 'graduate', 6.0: 'postgraduate'},
 'cov_occupation': {1.0: 'self_employed', 2.0: 'employee', 3.0: 'civil_servant', 4.0: 'unemployed', 5.0: 'student'}}
RENAME = {}
BLOCKS = {'martinezlopez_2020_brand_control': ['CONT1', 'CONT2', 'CONT3'],
 'martinezlopez_2020_commercial': ['COM1', 'COM2', 'COM3', 'COM4', 'COM5'],
 'martinezlopez_2020_congruence': ['CONG1', 'CONG2', 'CONG3'],
 'martinezlopez_2020_trust': ['CONF1', 'CONF2', 'CONF3'],
 'martinezlopez_2020_credibility': ['AUT1', 'AUT2', 'AUT3'],
 'martinezlopez_2020_interest': ['INT1', 'INT2', 'INT3'],
 'martinezlopez_2020_behavior': ['COMP1', 'COMP2', 'COMP3']}
# (lo, hi) response range per table
RANGES = {'martinezlopez_2020_brand_control': (1, 7),
 'martinezlopez_2020_commercial': (1, 7),
 'martinezlopez_2020_congruence': (1, 7),
 'martinezlopez_2020_trust': (1, 7),
 'martinezlopez_2020_credibility': (1, 7),
 'martinezlopez_2020_interest': (1, 7),
 'martinezlopez_2020_behavior': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Income': 'codes 6-7 used in the data without value labels',
 'ID': 'per-condition counter, not a respondent key (row index used)',
 'CEL': 'celebrity flag, implied by the condition',
 'FAC1_1': 'factor score',
 'FAC2_1': 'factor score',
 'FAC3_1': 'factor score',
 'FAC4_1': 'factor score',
 'FAC5_1': 'factor score',
 'FAC6_1': 'factor score',
 'BranCon': 'composite score',
 'Trust_I': 'composite score',
 'Cred_ps\u200e': 'composite score',
 'Commer': 'composite score',
 'Interes': 'composite score',
 'Willing': 'composite score'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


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
