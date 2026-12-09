#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2022.919764.s001
# DOI: 10.3389/fpsyg.2022.919764.s001 (data); paper 10.3389/fpsyg.2022.919764
#   Megreya AM, Al-Emadi AA, Moustafa AA (2023). Table_1_The Arabic version of the modified-abbreviated math anxiety scale: Psychometric properties, gender differences, and associations with different forms of anxiety and math achievement.XLSX [Data set]. figshare. https://doi.org/10.3389/fpsyg.2022.919764.s001
# License: CC BY 4.0 (figshare record)
# Data: the Table 1 XLSX of the Frontiers article, sheet 'All Data' (1,071 students; the Codes sheet gives gender
#   1 = female, 2 = male). Block names follow the column prefixes and the article (mAMAS, science anxiety, test anxiety
#   subscales, general anxiety, internet-use subscales). Track (arts/science) and nationality are carried as deposited codes.
# Covariates: gender, grade (7-12), age, track (deposited code), nationality (deposited code), math and science marks.
# Screens: 2 whole-row duplicates over items + covariates (varied pairs 1-2 rows apart); kept, pinned.
# PII: none
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://ndownloader.figshare.com/files/38715888'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 1071
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = None
COVS = {'Gender': 'cov_gender',
 'Grade': 'cov_grade',
 'Age': 'cov_age',
 'Arts/Science': 'cov_track',
 'Nationality': 'cov_nationality',
 'Math_marks': 'cov_math_mark',
 'Science Marks': 'cov_science_mark'}
COV_MAPS = {'cov_gender': {1.0: 'female', 2.0: 'male'}}
RENAME = {}
BLOCKS = {'megreya_2022_math_anxiety': ['MA01', 'MA02', 'MA03', 'MA04', 'MA05', 'MA06', 'MA07', 'MA08', 'MA09'],
 'megreya_2022_science_anxiety': ['SA01', 'SA02', 'SA03', 'SA04', 'SA05', 'SA06', 'SA07', 'SA08', 'SA09'],
 'megreya_2022_test_anxiety': ['TA01',
                               'TA02',
                               'TA03',
                               'TA04',
                               'TA05',
                               'TA06',
                               'TA07',
                               'TA08',
                               'TA09',
                               'TA10',
                               'TA11',
                               'TA12'],
 'megreya_2022_general_anxiety': ['GA_01', 'GA_02', 'GA_03', 'GA_04', 'GA_05', 'GA_06', 'GA_07', 'GA_08', 'GA_09'],
 'megreya_2022_internet_addiction': ['IA01', 'IA02', 'IA03', 'IA04', 'IA05', 'IA06']}
# (lo, hi) response range per table
RANGES = {'megreya_2022_math_anxiety': (1, 5),
 'megreya_2022_science_anxiety': (1, 5),
 'megreya_2022_test_anxiety': (1, 6),
 'megreya_2022_general_anxiety': (0, 3),
 'megreya_2022_internet_addiction': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'SLA': 'composite score, not carried',
 'SEA': 'composite score, not carried',
 'TSA': 'composite score, not carried',
 'social_derogation': 'composite score, not carried',
 'cognitive_obstruction': 'composite score, not carried',
 'physiological_tenseness': 'composite score, not carried',
 'TA_Total': 'composite score, not carried',
 'GA_SUM': 'composite score, not carried',
 'MLA': 'composite score, not carried',
 'MEA': 'composite score, not carried',
 'TMA': 'composite score, not carried',
 'Obsession': 'composite score, not carried',
 'Neglect': 'composite score, not carried',
 'Control disorder': 'composite score, not carried',
 'SUM': 'composite score, not carried',
 'Unnamed: 7': 'empty column',
 'Unnamed: 8': 'empty column',
 'Unnamed: 9': 'empty column',
 'Unnamed: 10': 'empty column',
 'Unnamed: 11': 'empty column',
 'Unnamed: 20': 'empty column',
 'Unnamed: 37': 'empty column',
 'Unnamed: 48': 'empty column',
 'Unnamed: 61': 'empty column'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='All Data', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """Six trailing rows are empty. TA06R-TA09R (1-6) and GA_04R (0-3) are stored reverse-scored: the deposit's TA_Total
    and GA_SUM are the sums/means of the columns as stored, and the four TA columns correlate positively with the other
    TA items. Raw responses restored (7 - x, 3 - x). TA10 holds one 0 and MA09 one 6, outside their scales: set missing."""
    d = d[d["Gender"].notna()].reset_index(drop=True)
    for c in ["TA06R", "TA07R", "TA08R", "TA09R"]:
        d[c[:-1]] = 7 - d[c]
    d["GA_04"] = 3 - d["GA_04R"]
    d.loc[d["TA10"] == 0, "TA10"] = np.nan
    d.loc[d["MA09"] == 6, "MA09"] = np.nan
    return d.drop(columns=["TA06R", "TA07R", "TA08R", "TA09R", "GA_04R"])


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
