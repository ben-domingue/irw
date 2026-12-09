#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/9g54s557ts
# DOI: 10.17632/9g54s557ts.1 (data)
#   Oppong S (2026). How and When Green Human Resource Management Fosters Employee Green Behaviour: Affective and Attentional Pathways and the Boundary of Person–Organisation Fit [Data set]. Mendeley Data. https://doi.org/10.17632/9g54s557ts.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: DATASET.xlsx (sheet Data), 503 employees, 1-7. Construct names from the record abstract (GHRM, green
#   harmonious passion, green mindfulness, environmental person-organisation fit, employee green behaviour); EGBT/EGBP
#   are two EGB blocks whose letters are not expanded, MV is not expanded.
# Covariates: gender, age band, education, tenure years, job level, organisation size, industry, employment type (deposited codes).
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
URL = 'https://data.mendeley.com/public-api/zip/9g54s557ts/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'How and When Green Human Resource Management Foste/DATASET.xlsx'
N_ROWS = 503
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender',
 'Age_band': 'cov_age_band',
 'Education': 'cov_education',
 'Tenure_years': 'cov_tenure_years',
 'Job_level': 'cov_job_level',
 'Org_size': 'cov_org_size',
 'Industry': 'cov_industry',
 'Employment_type': 'cov_employment_type'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'oppong_2026_ghrm': ['GHRM1', 'GHRM2', 'GHRM3', 'GHRM4', 'GHRM5', 'GHRM6'],
 'oppong_2026_green_harmonious_passion': ['GHP1', 'GHP2', 'GHP3', 'GHP4', 'GHP5'],
 'oppong_2026_green_mindfulness': ['GM1', 'GM2', 'GM3', 'GM4'],
 'oppong_2026_env_person_org_fit': ['EPOF1', 'EPOF2', 'EPOF3', 'EPOF4'],
 'oppong_2026_egbt': ['EGBT1', 'EGBT2', 'EGBT3'],
 'oppong_2026_egbp': ['EGBP1', 'EGBP2', 'EGBP3'],
 'oppong_2026_mv': ['MV1', 'MV2', 'MV3']}
# (lo, hi) response range per table
RANGES = {'oppong_2026_ghrm': (1, 7),
 'oppong_2026_green_harmonious_passion': (1, 7),
 'oppong_2026_green_mindfulness': (1, 7),
 'oppong_2026_env_person_org_fit': (1, 7),
 'oppong_2026_egbt': (1, 7),
 'oppong_2026_egbp': (1, 7),
 'oppong_2026_mv': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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
