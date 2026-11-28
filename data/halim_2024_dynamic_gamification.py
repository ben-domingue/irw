#!/usr/bin/env python3
# Source: https://zenodo.org/records/13953035 and https://zenodo.org/records/13909805
# DOI: 10.5281/zenodo.13953035 (data); 10.5281/zenodo.13909805 (data)
#   Halim E, Artahni L, Wijaya LA, Muliawan TN (2024). Analysis of Dynamics Gamification in Education to Enhance
#   Student's Learning Satisfaction [Data set]. Zenodo. Muliawan TN, Wijaya LA, Artahni L, Halim E (2024). Enhancing
#   Student Academic Performance Through The Implementation of Dynamic Gamification in Educational Settings [Data set].
#   Zenodo.
# License: CC BY 4.0 (both Zenodo records)
# Data: the same 400 Indonesian students in both deposits: their 30 shared columns (GA, MO, LE, SA) agree on every
#   row in the deposited order (asserted below), so the two files are one sample and are joined by row. 13953035 adds
#   GE, GD, GM and KN; 13909805 adds AP, RE and CO. All 1-5. Each record's description lists its constructs in the
#   order of the file's column blocks: 13953035 "gamification, game elements, dynamics, mechanics, motivation, learning
#   engagement, learning satisfaction, and knowledge" (GA, GE, GD, GM, MO, LE, SA, KN); 13909805 "motivation, learning
#   engagement, academic achievement, relevance, confidence, and satisfaction" (blocks MO, LE, SA, AP, RE, CO). Papers:
#   IEEE ICIMCIS 2024, doi:10.1109/ICIMCIS63449.2024.10956346; IEEE CENIM 2024, doi:10.1109/CENIM64038.2024.10882727.
# Tables, item = the deposit's code, names by that order: _gamification (GA), _game_elements (GE), _game_dynamics
#   (GD), _game_mechanics (GM), _motivation (MO), _learning_engagement (LE), _satisfaction (SA), _knowledge (KN),
#   _academic_performance (AP), _relevance (RE), _confidence (CO).
# Covariates: none in the files.
# Screens: no timestamp; 30 rows of the joined file repeat another row, all straightliners or all-5s-but-one, scattered;
#   pinned below.
# PII: none.
# Item text: not shipped -- codes only in the deposits.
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
URL = 'https://zenodo.org/api/records/13953035/files/2.%20Data%20Set-Analysis%20of%20Dynamics%20Gamification%20in%20Education%20to%20%20Enhance%20Student%E2%80%99s%20Learning%20Satisfaction.xlsx/content'
N_ROWS = 400
EXPECTED_DUP_ROWS = 30
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'halim_2024_gamification': ['GA1', 'GA2', 'GA3', 'GA4', 'GA5', 'GA6', 'GA7'],
 'halim_2024_game_elements': ['GE1', 'GE2', 'GE3', 'GE4', 'GE5', 'GE6'],
 'halim_2024_game_dynamics': ['GD1', 'GD2', 'GD3', 'GD4', 'GD5', 'GD6', 'GD7'],
 'halim_2024_game_mechanics': ['GM1', 'GM2', 'GM3', 'GM4', 'GM5', 'GM6', 'GM7'],
 'halim_2024_motivation': ['MO1', 'MO2', 'MO3', 'MO4', 'MO5', 'MO6', 'MO7', 'MO8'],
 'halim_2024_learning_engagement': ['LE1', 'LE2', 'LE3', 'LE4', 'LE5', 'LE6', 'LE7', 'LE8'],
 'halim_2024_satisfaction': ['SA1', 'SA2', 'SA3', 'SA4', 'SA5', 'SA6', 'SA7'],
 'halim_2024_knowledge': ['KN1', 'KN2', 'KN3', 'KN4', 'KN5'],
 'halim_2024_academic_performance': ['AP1', 'AP2', 'AP3', 'AP4', 'AP5', 'AP6'],
 'halim_2024_relevance': ['RE1', 'RE2', 'RE3', 'RE4', 'RE5', 'RE6'],
 'halim_2024_confidence': ['CO1', 'CO2', 'CO3', 'CO4', 'CO5', 'CO6', 'CO7']}
# (lo, hi) response range per table
RANGES = {'halim_2024_gamification': (1, 5),
 'halim_2024_game_elements': (1, 5),
 'halim_2024_game_dynamics': (1, 5),
 'halim_2024_game_mechanics': (1, 5),
 'halim_2024_motivation': (1, 5),
 'halim_2024_learning_engagement': (1, 5),
 'halim_2024_satisfaction': (1, 5),
 'halim_2024_knowledge': (1, 5),
 'halim_2024_academic_performance': (1, 5),
 'halim_2024_relevance': (1, 5),
 'halim_2024_confidence': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

URL_B = "https://zenodo.org/api/records/13909805/files/Open%20Data%20Enhancing%20Paper%201.xlsx/content"


def load(content):
    a = pd.read_excel(io.BytesIO(content))
    r = requests.get(URL_B, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    b = pd.read_excel(io.BytesIO(r.content))
    shared = [c for c in a.columns if c in b.columns]
    assert len(shared) == 30 and len(a) == len(b) == 400
    assert (a[shared].values == b[shared].values).all(), "the two deposits are not the same sample"
    return pd.concat([a, b[[c for c in b.columns if c not in shared]]], axis=1)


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
