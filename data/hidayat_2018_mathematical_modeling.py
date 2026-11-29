#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/7302953
# DOI: 10.1371/journal.pone.0206211 (paper; S2 data)
#   Hidayat R, Zulnaidi H, Syed Zamri SNA (2018). Roles of metacognition and achievement goals in mathematical
#   modeling competency: A structural equation modeling analysis. PLOS ONE 13(11): e0206211.
# License: CC BY 4.0 (PLOS article and its figshare supplement)
# Data: pone.0206211.s002.xls, sheet Data2: 538 Indonesian mathematics-education students. Q1-Q22 are the modelling
#   competency test items scored 0-2; metacognition items A* (awareness), C* (cognitive strategy), P* (planning), S*
#   (self-checking), 1-5; achievement-goal items X1-X18, 1-7 (3 x 2 achievement goal questionnaire; the deposit's six
#   goal means). The subscale means (Awareness ... Metacognition) are not carried.
# Tables, item = the deposit's code: _modeling_competency (Q1-22, 0-2), _metacognition (20 items, 1-5),
#   _achievement_goals (X1-18, 1-7).
# Covariates: cov_gender (1/2 as coded; the paper reports 483 male and 55 female, matching 1 = male) and cov_semester.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: not shipped -- codes only; s001.pdf in the same supplement is a research permit letter, not the
#   questionnaire (checked 2026-11-29).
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
URL = 'https://ndownloader.figshare.com/files/13489655'
N_ROWS = 538
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Gender': 'cov_gender', 'Sem': 'cov_semester'}
COV_MAPS = {'cov_gender': {1: 'male', 2: 'female'}}
BLOCKS = {'hidayat_2018_modeling_competency': ['Q1',
                                      'Q2',
                                      'Q3',
                                      'Q4',
                                      'Q5',
                                      'Q6',
                                      'Q7',
                                      'Q8',
                                      'Q9',
                                      'Q10',
                                      'Q11',
                                      'Q12',
                                      'Q13',
                                      'Q14',
                                      'Q15',
                                      'Q16',
                                      'Q17',
                                      'Q18',
                                      'Q19',
                                      'Q20',
                                      'Q21',
                                      'Q22'],
 'hidayat_2018_metacognition': ['A1',
                                'A5',
                                'A11',
                                'A16',
                                'A20',
                                'C2',
                                'C7',
                                'C10',
                                'C15',
                                'C17',
                                'P3',
                                'P4',
                                'P8',
                                'P13',
                                'P18',
                                'S6',
                                'S9',
                                'S12',
                                'S14',
                                'S19'],
 'hidayat_2018_achievement_goals': ['X1',
                                    'X4',
                                    'X9',
                                    'X2',
                                    'X5',
                                    'X11',
                                    'X6',
                                    'X8',
                                    'X10',
                                    'X3',
                                    'X7',
                                    'X12',
                                    'X13',
                                    'X14',
                                    'X15',
                                    'X16',
                                    'X17',
                                    'X18']}
# (lo, hi) response range per table
RANGES = {'hidayat_2018_modeling_competency': (0, 2),
 'hidayat_2018_metacognition': (1, 5),
 'hidayat_2018_achievement_goals': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Assigning_Variable': 'subscale mean',
 'Awareness': 'subscale mean',
 'Clarifying_Goal': 'subscale mean',
 'Cognitive_Strategy': 'subscale mean',
 'Formulating_Math': 'subscale mean',
 'Formulating_Problem': 'subscale mean',
 'Goal_Achievement': 'subscale mean',
 'Graphical_Representation': 'subscale mean',
 'Interpreting_Result': 'subscale mean',
 'Mathematical_Modeling': 'subscale mean',
 'Metacognition': 'subscale mean',
 'Other_Approach_Goal': 'subscale mean',
 'Other_Avoidence_Goal': 'subscale mean',
 'Planning': 'subscale mean',
 'Selecting_Model': 'subscale mean',
 'Self_Approach_Goal': 'subscale mean',
 'Self_Avoidance_Goal': 'subscale mean',
 'Self_Cheking': 'subscale mean',
 'Simplifying_Assumptions': 'subscale mean',
 'Task_Approach_Goal': 'subscale mean',
 'Task_Avoidance_Goal': 'subscale mean'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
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
