#!/usr/bin/env python3
# Source: https://zenodo.org/records/23238244
# DOI: 10.5281/zenodo.23238244 (data); paper 10.1103/nvf1-zrq8
#   Becker E, Wunsche J, Veith J, Schrader J, Bitzenbauer P (2026). Comparing AI chatbot, tiered, and textual support
#   in physics problem solving: Effects on cognitive load and affective-motivational outcomes. Physical Review Physics
#   Education Research 22, 020139.
# License: CC BY 4.0 (Zenodo record; readme.txt)
# Data: data.xlsx, Sheet1: 275 German secondary-school students in three support conditions, pretest and post-test
#   in separate columns. readme.txt is the codebook: every scale, its items, its wave, and the response scale (1 = does
#   not apply at all .. 5 = fully applies).
# Tables, item = the readme's item code without its wave suffix (SE1pre and SE1post are both SE1), wave = pre / post:
#   pretest only -- _dispositional_interest (DI1-6), _self_regulation (SR1-9); both waves -- _self_efficacy (SE1-7),
#   _enjoyment (EE1-4), _hope (EH1-4), _anxiety (EA1-4), _hopelessness (EHL1-4); post-test only -- _intrinsic_load
#   (ICL1-2), _extraneous_load_task (ECLA1-3, related to the exercise), _extraneous_load_support (ECLL1-3, related to
#   the support), _situational_interest (SI1-6). All 1-5. The scale means, the prior-knowledge total, timestamps,
#   durations and the single task-experience items UA, UL, H and V are not carried.
# id: a row index (Kuerzel is the study's anonymous code; not carried).
# Covariates (readme labels): cov_condition (chatbot / tiered / textual), cov_class, cov_gender, cov_school_type,
#   cov_home_language.
# Screens: questionnaire timestamps present; no whole-row duplicates.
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
URL = 'https://zenodo.org/api/records/23238244/files/data.xlsx/content'
N_ROWS = 550
EXPECTED_DUP_ROWS = 0
ID_COL = 'row'
WAVE_COL = 'wave_label'
COVS = {'Gender': 'cov_gender',
 'Schulform': 'cov_school_type',
 'Sprache': 'cov_home_language',
 'class': 'cov_class',
 'group': 'cov_condition'}
COV_MAPS = {'cov_condition': {'chatbot': 'chatbot', 'gestufteHilfe': 'tiered', 'lehrbuch': 'textual'},
 'cov_gender': {'D': 'diverse', 'M': 'male', 'W': 'female'},
 'cov_home_language': {'deutsch': 'german', 'nichtDeutsch': 'other'},
 'cov_school_type': {'GYM': 'gymnasium', 'HS': 'hauptschule', 'OS': 'oberschule'}}
BLOCKS = {'becker_2026_dispositional_interest': ['DI1', 'DI2', 'DI3', 'DI4', 'DI5', 'DI6'],
 'becker_2026_self_regulation': ['SR1', 'SR2', 'SR3', 'SR4', 'SR5', 'SR6', 'SR7', 'SR8', 'SR9'],
 'becker_2026_self_efficacy': ['SE1', 'SE2', 'SE3', 'SE4', 'SE5', 'SE6', 'SE7'],
 'becker_2026_enjoyment': ['EE1', 'EE2', 'EE3', 'EE4'],
 'becker_2026_hope': ['EH1', 'EH2', 'EH3', 'EH4'],
 'becker_2026_anxiety': ['EA1', 'EA2', 'EA3', 'EA4'],
 'becker_2026_hopelessness': ['EHL1', 'EHL2', 'EHL3', 'EHL4'],
 'becker_2026_intrinsic_load': ['ICL1', 'ICL2'],
 'becker_2026_extraneous_load_task': ['ECLA1', 'ECLA2', 'ECLA3'],
 'becker_2026_extraneous_load_support': ['ECLL1', 'ECLL2', 'ECLL3'],
 'becker_2026_situational_interest': ['SI1', 'SI2', 'SI3', 'SI4', 'SI5', 'SI6']}
# (lo, hi) response range per table
RANGES = {'becker_2026_dispositional_interest': (1, 5),
 'becker_2026_self_regulation': (1, 5),
 'becker_2026_self_efficacy': (1, 5),
 'becker_2026_enjoyment': (1, 5),
 'becker_2026_hope': (1, 5),
 'becker_2026_anxiety': (1, 5),
 'becker_2026_hopelessness': (1, 5),
 'becker_2026_intrinsic_load': (1, 5),
 'becker_2026_extraneous_load_task': (1, 5),
 'becker_2026_extraneous_load_support': (1, 5),
 'becker_2026_situational_interest': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

PRE = ["DI", "SR"]
BOTH = ["SE", "EE", "EH", "EA", "EHL"]
POST = ["ICL", "ECLA", "ECLL", "SI"]
COVCOLS = ["group", "class", "Gender", "Schulform", "Sprache"]


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 275 and d["Kuerzel"].is_unique
    d["row"] = range(1, len(d) + 1)
    rx = lambda stems, suf: {c: c[:len(c) - len(suf)] if suf else c for c in d.columns
                             if re.fullmatch(r"(%s)\d+%s" % ("|".join(stems), suf), c)}
    pre = {**rx(PRE, ""), **rx(BOTH, "pre")}
    post = {**rx(BOTH, "post"), **rx(POST, "")}
    a = d[["row"] + COVCOLS + list(pre)].rename(columns=pre)
    a["wave_label"] = "pre"
    b = d[["row"] + COVCOLS + list(post)].rename(columns=post)
    b["wave_label"] = "post"
    return pd.concat([a, b], ignore_index=True)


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
