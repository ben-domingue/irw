#!/usr/bin/env python3
# Source: https://zenodo.org/records/5482741
# DOI: 10.5281/zenodo.5482741 (data); paper 10.3390/su13063011
#   Rodriguez S, Valle A, Pineiro I, Vieites T, Gonzalez-Suarez R, Rodriguez-Llorente C (2020). School engagement, SRL
#   and academic achievement [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata and the deposit's README)
# Data: "Manuscript_School Engagment.sav", 717 Spanish primary-school pupils (5th-6th grade, curso 5/6), pretest
#   wave. Item blocks ECE1-19 (school engagement; the deposit's PRE_ENG_EMOC/_COGN/_COND means are its emotional,
#   cognitive and behavioural subscales) and IEA1-28 (homework self-regulation; the PRE_*_Manage / Maladaptive means are
#   its environment, time, information-and-help and maladaptive subscales), all 1-5. The README defers item wording to
#   the paper; the subscale membership is not stated item by item, so each instrument is one table.
# Tables, item = the deposit's code: _school_engagement (ECE1-19), _homework_srl (IEA1-28).
# id: a row index (alumno.pret is a within-class number, 1-26).
# Covariates (SPSS value labels): cov_sex, cov_grade (5 / 6), cov_country_origin, cov_math_mark and
#   cov_language_mark (insuficiente .. sobresaliente). School (coleg.pret, named schools) and class group are not
#   carried; every composite, z-score and latent-profile column is not carried.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: not shipped -- codes only in the deposit; wording in the paper.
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
URL = 'https://zenodo.org/api/records/5482741/files/Manuscript_School%20Engagment.sav/content'
N_ROWS = 717
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'curso.pret': 'cov_grade',
 'pais.pret': 'cov_country_origin',
 'ren.leng.pret': 'cov_language_mark',
 'ren.mat.pret': 'cov_math_mark',
 'sexo.pret': 'cov_sex'}
COV_MAPS = {'cov_country_origin': {1: 'spain',
                        2: 'portugal',
                        3: 'uruguay',
                        4: 'venezuela',
                        5: 'russia',
                        6: 'usa',
                        7: 'colombia',
                        8: 'ethiopia',
                        9: 'dominican_republic',
                        10: 'philippines',
                        11: 'italy',
                        12: 'argentina',
                        13: 'france',
                        14: 'vietnam',
                        15: 'switzerland',
                        16: 'brazil',
                        17: 'peru',
                        18: 'africa',
                        19: 'china',
                        20: 'uk',
                        21: 'cuba',
                        22: 'ireland',
                        23: 'panama',
                        24: 'ukraine',
                        25: 'senegal'},
 'cov_language_mark': {1: 'insuficiente', 2: 'suficiente', 3: 'bien', 4: 'notable', 5: 'sobresaliente'},
 'cov_math_mark': {1: 'insuficiente', 2: 'suficiente', 3: 'bien', 4: 'notable', 5: 'sobresaliente'},
 'cov_sex': {1: 'male', 2: 'female'}}
BLOCKS = {'rodriguez_2020_school_engagement': ['ECE1.pret',
                                      'ECE2.pret',
                                      'ECE3.pret',
                                      'ECE4.pret',
                                      'ECE5.pret',
                                      'ECE6.pret',
                                      'ECE7.pret',
                                      'ECE8.pret',
                                      'ECE9.pret',
                                      'ECE10.pret',
                                      'ECE11.pret',
                                      'ECE12.pret',
                                      'ECE13.pret',
                                      'ECE14.pret',
                                      'ECE15.pret',
                                      'ECE16.pret',
                                      'ECE17.pret',
                                      'ECE18.pret',
                                      'ECE19.pret'],
 'rodriguez_2020_homework_srl': ['IEA1.pret',
                                 'IEA2.pret',
                                 'IEA3.pret',
                                 'IEA4.pret',
                                 'IEA5.pret',
                                 'IEA6.pret',
                                 'IEA7.pret',
                                 'IEA8.pret',
                                 'IEA9.pret',
                                 'IEA10.pret',
                                 'IEA11.pret',
                                 'IEA12.pret',
                                 'IEA13.pret',
                                 'IEA14.pret',
                                 'IEA15.pret',
                                 'IEA16.pret',
                                 'IEA17.pret',
                                 'IEA18.pret',
                                 'IEA19.pret',
                                 'IEA20.pret',
                                 'IEA21.pret',
                                 'IEA22.pret',
                                 'IEA23.pret',
                                 'IEA24.pret',
                                 'IEA25.pret',
                                 'IEA26.pret',
                                 'IEA27.pret',
                                 'IEA28.pret']}
# (lo, hi) response range per table
RANGES = {'rodriguez_2020_school_engagement': (1, 5), 'rodriguez_2020_homework_srl': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Desadaptativo': 'composite / z-score / profile / school / class group',
 'Gesti_Infor': 'composite / z-score / profile / school / class group',
 'Gestión_Entorno': 'composite / z-score / profile / school / class group',
 'Gestión_Tiempo': 'composite / z-score / profile / school / class group',
 'LPA_3perfiles': 'composite / z-score / profile / school / class group',
 'LPA_4perfiles': 'composite / z-score / profile / school / class group',
 'PRE_Behavior_Engage': 'composite / z-score / profile / school / class group',
 'PRE_Cognitive_Engage': 'composite / z-score / profile / school / class group',
 'PRE_ENG_COGN': 'composite / z-score / profile / school / class group',
 'PRE_ENG_COND': 'composite / z-score / profile / school / class group',
 'PRE_ENG_EMOC': 'composite / z-score / profile / school / class group',
 'PRE_Emotion_Engage': 'composite / z-score / profile / school / class group',
 'PRE_Enviroment_Manage': 'composite / z-score / profile / school / class group',
 'PRE_Information_help_Manage': 'composite / z-score / profile / school / class group',
 'PRE_Maladapative_Behavior': 'composite / z-score / profile / school / class group',
 'PRE_Time_Manage': 'composite / z-score / profile / school / class group',
 'ZPRE_ENG_COGN': 'composite / z-score / profile / school / class group',
 'ZPRE_ENG_COND': 'composite / z-score / profile / school / class group',
 'ZPRE_ENG_EMOC': 'composite / z-score / profile / school / class group',
 'alumno.pret': 'composite / z-score / profile / school / class group',
 'coleg.pret': 'composite / z-score / profile / school / class group',
 'enviroment_manag': 'composite / z-score / profile / school / class group',
 'grup.pret': 'composite / z-score / profile / school / class group',
 'informati_manag': 'composite / z-score / profile / school / class group',
 'maladaptative_behavior': 'composite / z-score / profile / school / class group',
 'time_manag': 'composite / z-score / profile / school / class group'}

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
