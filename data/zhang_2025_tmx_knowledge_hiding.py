#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/kz8m6g5vmd
# DOI: 10.17632/kz8m6g5vmd.1 (data)
#   Zhang Z, Takahashi Y (2025). How and when team-member exchange influences knowledge hiding behaviors: A moderated dual-pathway model [Data set]. Mendeley Data. https://doi.org/10.17632/kz8m6g5vmd.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: the Study 1 workbook (sheet data), 459 employees, 1-5. Constructs from the record description (team-member
#   exchange, job embeddedness, work alienation, knowledge hiding, learning goal orientation). Study 2 (the record's
#   experiment, 128 participants with TMX manipulated, its own file) is not shipped: responses there depend on the
#   assigned condition and the sample is a different design.
# Covariates: gender (0/1), age, work years, education (deposited codes).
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
URL = 'https://data.mendeley.com/public-api/zip/kz8m6g5vmd/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'How and when team-member exchange influences knowl/Study 1 field study data.xlsx'
N_ROWS = 459
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender', 'Age': 'cov_age', 'Worktime': 'cov_work_years', 'Edu': 'cov_education'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'zhang_2025_tmx_lgo': ['LGO1', 'LGO2', 'LGO3', 'LGO4', 'LGO5'],
 'zhang_2025_tmx_tmx': ['TMX1', 'TMX2', 'TMX3', 'TMX4', 'TMX5', 'TMX6', 'TMX7', 'TMX8', 'TMX9', 'TMX10'],
 'zhang_2025_tmx_job_embeddedness': ['JE1', 'JE2', 'JE3', 'JE4', 'JE5', 'JE6', 'JE7'],
 'zhang_2025_tmx_work_alienation': ['WA1', 'WA2', 'WA3', 'WA4', 'WA5', 'WA6', 'WA7', 'WA8'],
 'zhang_2025_tmx_knowledge_hiding': ['KH1',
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
RANGES = {'zhang_2025_tmx_lgo': (1, 5),
 'zhang_2025_tmx_tmx': (1, 5),
 'zhang_2025_tmx_job_embeddedness': (1, 5),
 'zhang_2025_tmx_work_alienation': (1, 5),
 'zhang_2025_tmx_knowledge_hiding': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'TMX': 'composite / centred composite / interaction',
 'JE': 'composite / centred composite / interaction',
 'WA': 'composite / centred composite / interaction',
 'KH': 'composite / centred composite / interaction',
 'LGO': 'composite / centred composite / interaction',
 'TMX_C': 'composite / centred composite / interaction',
 'LGO_C': 'composite / centred composite / interaction',
 'JE_C': 'composite / centred composite / interaction',
 'WA_C': 'composite / centred composite / interaction',
 'INT': 'composite / centred composite / interaction'}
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
