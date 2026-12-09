#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/bg5x7sm7pd
# DOI: 10.17632/bg5x7sm7pd.1 (data)
#   Safdar A (2024). Degree Centrality and Knowledge Hiding [Data set]. Mendeley Data. https://doi.org/10.17632/bg5x7sm7pd.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: Data.sav, 265 respondents, 1-5 (SPSS labels strongly disagree .. strongly agree). KH is knowledge hiding
#   (title); FOLP, CPC and POP are not expanded anywhere in the deposit (codes kept).
# Covariates: gender, education (SPSS codes, labels in the .sav), age, experience.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- the .sav variable labels repeat the codes.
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
URL = 'https://data.mendeley.com/public-api/zip/bg5x7sm7pd/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Degree Centrality and Knowledge Hiding/Data.sav'
N_ROWS = 265
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender', 'Education': 'cov_education', 'Age': 'cov_age', 'Experience': 'cov_experience'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'safdar_2024_folp': ['FOLP1', 'FOLP2', 'FOLP3'],
 'safdar_2024_cpc': ['CPC1', 'CPC2', 'CPC3', 'CPC4'],
 'safdar_2024_pop': ['POP1',
                     'POP2',
                     'POP3',
                     'POP4',
                     'POP5',
                     'POP6',
                     'POP7',
                     'POP8',
                     'POP9',
                     'POP10',
                     'POP11',
                     'POP12',
                     'POP13',
                     'POP14',
                     'POP15'],
 'safdar_2024_knowledge_hiding': ['KH1',
                                  'KH2',
                                  'KH3',
                                  'KH4',
                                  'KH5',
                                  'KH6',
                                  'KH7',
                                  'KH8',
                                  'KH9',
                                  'KH10',
                                  'KH11',
                                  'KH12']}
# (lo, hi) response range per table
RANGES = {'safdar_2024_folp': (1, 5),
 'safdar_2024_cpc': (1, 5),
 'safdar_2024_pop': (1, 5),
 'safdar_2024_knowledge_hiding': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'DC': 'degree centrality, a network score (not an item)',
 'FOLP_AVG': 'composite',
 'CPC_AVG': 'composite',
 'KH_AVG': 'composite'}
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
