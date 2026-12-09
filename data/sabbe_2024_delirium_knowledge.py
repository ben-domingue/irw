#!/usr/bin/env python3
# Source: https://zenodo.org/records/11485761
# DOI: 10.5281/zenodo.11485761 (data)
#   Sabbe K, Loots E, van der Mast R, Van Rompaey B (2024). Consolidated dataset of a pre-post study to test an interactive blended learning approach for delirium management in Belgian Nursing Homes [Data set]. Zenodo. https://doi.org/10.5281/zenodo.11485761
# License: CC BY 4.0 (Zenodo record)
# Data: Database_delirium_blended_learning_total.sav, 404 rows (Number). Pre-test DKQ (35 knowledge items, 0/1;
#   the item sum equals Pre_DKQ_total) and SCDI (20 items, 1-4) as named in the record description.
# Covariates: year of the programme, age (whole years), gender, diploma, diploma country, in training, prior delirium training, years in healthcare (codes; labels in the .sav).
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
URL = 'https://zenodo.org/api/records/11485761/files/Database_delirium_blended_learning_total.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 399
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'Number'
COVS = {'Year': 'cov_year',
 'age_years': 'cov_age',
 'Gender': 'cov_gender',
 'Diploma': 'cov_diploma',
 'Diploma_country': 'cov_diploma_country',
 'Training_now': 'cov_in_training',
 'Training_delirium': 'cov_prior_delirium_training',
 'Work_healthcare': 'cov_years_healthcare'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'sabbe_2024_dkq': ['Pre_DKQ_1',
                    'Pre_DKQ_2',
                    'Pre_DKQ_3',
                    'Pre_DKQ_4',
                    'Pre_DKQ_5',
                    'Pre_DKQ_6',
                    'Pre_DKQ_7',
                    'Pre_DKQ_8',
                    'Pre_DKQ_9',
                    'Pre_DKQ_10',
                    'Pre_DKQ_11',
                    'Pre_DKQ_12',
                    'Pre_DKQ_13',
                    'Pre_DKQ_14',
                    'Pre_DKQ_15',
                    'Pre_DKQ_16',
                    'Pre_DKQ_17',
                    'Pre_DKQ_18',
                    'Pre_DKQ_19',
                    'Pre_DKQ_20',
                    'Pre_DKQ_21',
                    'Pre_DKQ_22',
                    'Pre_DKQ_23',
                    'Pre_DKQ_24',
                    'Pre_DKQ_25',
                    'Pre_DKQ_26',
                    'Pre_DKQ_27',
                    'Pre_DKQ_28',
                    'Pre_DKQ_29',
                    'Pre_DKQ_30',
                    'Pre_DKQ_31',
                    'Pre_DKQ_32',
                    'Pre_DKQ_33',
                    'Pre_DKQ_34',
                    'Pre_DKQ_35'],
 'sabbe_2024_scdi': ['Pre_SCDI_1',
                     'Pre_SCDI_2',
                     'Pre_SCDI_3',
                     'Pre_SCDI_4',
                     'Pre_SCDI_5',
                     'Pre_SCDI_6',
                     'Pre_SCDI_7',
                     'Pre_SCDI_8',
                     'Pre_SCDI_9',
                     'Pre_SCDI_10',
                     'Pre_SCDI_11',
                     'Pre_SCDI_12',
                     'Pre_SCDI_13',
                     'Pre_SCDI_14',
                     'Pre_SCDI_15',
                     'Pre_SCDI_16',
                     'Pre_SCDI_17',
                     'Pre_SCDI_18',
                     'Pre_SCDI_19',
                     'Pre_SCDI_20']}
# (lo, hi) response range per table
RANGES = {'sabbe_2024_dkq': (0, 1), 'sabbe_2024_scdi': (1, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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


ITEMS = ['Pre_DKQ_1', 'Pre_DKQ_2', 'Pre_DKQ_3', 'Pre_DKQ_4', 'Pre_DKQ_5', 'Pre_DKQ_6', 'Pre_DKQ_7', 'Pre_DKQ_8', 'Pre_DKQ_9', 'Pre_DKQ_10', 'Pre_DKQ_11', 'Pre_DKQ_12', 'Pre_DKQ_13', 'Pre_DKQ_14', 'Pre_DKQ_15', 'Pre_DKQ_16', 'Pre_DKQ_17', 'Pre_DKQ_18', 'Pre_DKQ_19', 'Pre_DKQ_20', 'Pre_DKQ_21', 'Pre_DKQ_22', 'Pre_DKQ_23', 'Pre_DKQ_24', 'Pre_DKQ_25', 'Pre_DKQ_26', 'Pre_DKQ_27', 'Pre_DKQ_28', 'Pre_DKQ_29', 'Pre_DKQ_30', 'Pre_DKQ_31', 'Pre_DKQ_32', 'Pre_DKQ_33', 'Pre_DKQ_34', 'Pre_DKQ_35', 'Pre_SCDI_1', 'Pre_SCDI_2', 'Pre_SCDI_3', 'Pre_SCDI_4', 'Pre_SCDI_5', 'Pre_SCDI_6', 'Pre_SCDI_7', 'Pre_SCDI_8', 'Pre_SCDI_9', 'Pre_SCDI_10', 'Pre_SCDI_11', 'Pre_SCDI_12', 'Pre_SCDI_13', 'Pre_SCDI_14', 'Pre_SCDI_15', 'Pre_SCDI_16', 'Pre_SCDI_17', 'Pre_SCDI_18', 'Pre_SCDI_19', 'Pre_SCDI_20']
KEEP = ["Number", "Year", "Gender", "Diploma", "Diploma_country", "Training_now", "Training_delirium", "Work_healthcare"]


def prep(d):
    """pre-test items and covariates only. Age is deposited in fractional years and shipped floored. Not carried:
    the e_ and Post_ item blocks (66 and 109 respondents; the deposit does not say what the e_ wave is), shift and
    screening-practice questions, evaluation items, totals, group and sub-scale scores. Respondents with no pre-test
    answer on either block are dropped (404 -> 399)."""
    d = d[d[ITEMS].notna().any(axis=1)].copy()
    d["age_years"] = np.floor(d["Age"])
    return d[KEEP + ["age_years"] + ITEMS].reset_index(drop=True)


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
