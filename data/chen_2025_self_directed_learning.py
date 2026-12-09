#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/DLBZVA
# DOI: 10.7910/DVN/DLBZVA (data)
#   chen c (2025). The study on the relationship between self-directed learning readiness and learning effectiveness: a mediation model of self-efficacy [Data set]. Dataverse. https://doi.org/10.7910/DVN/DLBZVA
# License: CC0 1.0 (Dataverse record)
# Data: Self-directedLearningReadinessDataset-ENG2.xlsx, first sheet, 245 respondents (the file's index), 1-5.
#   Block names are the English headers. Items the authors marked '(deleted)' are kept (raw responses). The header
#   'Active learning14' appears twice (the two columns differ in 29% of rows): kept as activelearning14 and
#   activelearning14_1.
# Covariates: gender, grade, major (deposited codes).
# Screens: 6 whole-row duplicates over items + covariates: seven straightliners with the same demographics; kept, pinned.
# PII: place of origin dropped (geographic).
# Item text: not shipped -- headers name the dimension only.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/11056601'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 245
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 6
ID_COL = 'index'
COVS = {'Q1-gender': 'cov_gender', 'Q2-grade': 'cov_grade', 'Q3-major': 'cov_major'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'chen_2025_sdlr_efficient_learning': ['efficientlearning1',
                                       'efficientlearning2',
                                       'efficientlearning3_deleted',
                                       'efficientlearning4',
                                       'efficientlearning5'],
 'chen_2025_sdlr_love_of_learning': ['loveoflearning6',
                                     'loveoflearning7',
                                     'loveoflearning8',
                                     'loveoflearning9',
                                     'loveoflearning10'],
 'chen_2025_sdlr_active_learning': ['activelearning11',
                                    'activelearning12',
                                    'activelearning13',
                                    'activelearning14',
                                    'activelearning14_1'],
 'chen_2025_sdlr_response_level': ['responselevel1',
                                   'responselevel2',
                                   'responselevel3_deleted',
                                   'responseleve4',
                                   'responselevel5'],
 'chen_2025_sdlr_learning_level': ['learninglevel6', 'learninglevel7', 'learninglevel8', 'learninglevel9'],
 'chen_2025_sdlr_behavior_level': ['behaviorlevel_10',
                                   'behaviorlevel_11',
                                   'behaviorlevel_12',
                                   'behaviorlevel_13',
                                   'behaviorlevel_14'],
 'chen_2025_sdlr_self_efficacy': ['self_efficacy1',
                                  'self_efficacy2_deleted',
                                  'self_efficacy3',
                                  'self_efficacy4',
                                  'self_efficacy5',
                                  'self_efficacy6',
                                  'self_efficacy7',
                                  'self_efficacy8',
                                  'self_efficacy9',
                                  'self_efficacy10']}
# (lo, hi) response range per table
RANGES = {'chen_2025_sdlr_efficient_learning': (1, 5),
 'chen_2025_sdlr_love_of_learning': (1, 5),
 'chen_2025_sdlr_active_learning': (1, 5),
 'chen_2025_sdlr_response_level': (1, 5),
 'chen_2025_sdlr_learning_level': (1, 5),
 'chen_2025_sdlr_behavior_level': (1, 5),
 'chen_2025_sdlr_self_efficacy': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Efficient learning1245': 'composite',
 'Love of learning-total': 'composite',
 'Active learning-total': 'composite',
 'Response level 1245': 'composite',
 'Learning level-total': 'composite',
 'Behavior level-total': 'composite',
 'Self-efficacy-without Q2': 'composite',
 'zwdx': 'composite',
 'xxcx': 'composite',
 '14Qs': 'composite',
 '13Qs': 'composite',
 'Q4-place of origin': 'place of origin (geographic, dropped)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """item codes = header lower-cased, spaces removed, every other run of non-alphanumerics -> '_'
    ('Efficient learning3(deleted)' -> 'efficientlearning3_deleted', 'Active learning14.1' -> 'activelearning14_1')"""
    keep = ['Efficient learning1', 'Efficient learning2', 'Efficient learning3(deleted)', 'Efficient learning4', 'Efficient learning5', 'Love of learning6', 'Love of learning7', 'Love of learning8', 'Love of learning9', 'Love of learning10', 'Active learning11', 'Active learning12', 'Active learning13', 'Active learning14', 'Active learning14.1', 'Response level1', 'Response level2', 'Response level3(deleted)', 'Response leve4', 'Response level5', 'Learning level6', 'Learning level7', 'Learning level8', 'Learning level9', 'Behavior level-10', 'Behavior level-11', 'Behavior level-12', 'Behavior level-13', 'Behavior level-14', 'Self-efficacy 1', 'Self-efficacy 2(deleted)', 'Self-efficacy 3', 'Self-efficacy 4', 'Self-efficacy 5', 'Self-efficacy 6', 'Self-efficacy 7', 'Self-efficacy 8', 'Self-efficacy 9', 'Self-efficacy 10']
    d = d.rename(columns={c: re.sub(r"_+", "_", re.sub(r"[^0-9a-z]+", "_", c.strip().lower().replace(" ", ""))).strip("_") for c in keep})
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
