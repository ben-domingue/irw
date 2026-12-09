#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/bm8zgfns4y
# DOI: 10.17632/bm8zgfns4y.2 (data)
#   Lodeiros ML (2025). Corporate Social Responsibility, Customer Engagement Behaviour and Loyalty in multichannel banking   [Data set]. Mendeley Data. https://doi.org/10.17632/bm8zgfns4y.2
# License: CC BY 4.0 (Mendeley Data record)
# Data: the deposit workbook (sheet DATA), 529 customers, 1-5. Block names from the record description (CSR, trust,
#   service quality, satisfaction, customer engagement behaviour, loyalty); the CSR headers are typed CSR1, CR2, CRS3 and
#   kept as deposited. Loyalty has two items and is not shipped.
# Covariates: gender, age band, bank, profession (deposited codes).
# Screens: 5 whole-row duplicates over items + covariates, all one- or two-valued answer patterns (straight or near-straight); kept, pinned.
# PII: RESIDENCE dropped (geographic).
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
URL = 'https://data.mendeley.com/public-api/zip/bm8zgfns4y/download/2'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Corporate Social Responsibility, Customer Engagement Behaviour and Loyalty in multichannel banking/DATA--Corporate Social Responsibility, Customer Engagement Behaviour and Loyalty in multichannel banking.xlsx'
N_ROWS = 529
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 5
ID_COL = None
COVS = {'GENDER': 'cov_gender', 'AGE': 'cov_age_band', 'BANK': 'cov_bank', 'PROFESSION': 'cov_profession'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'lodeiros_2025_service_quality': ['SQ1', 'SQ2', 'SQ3', 'SQ4'],
 'lodeiros_2025_trust': ['TRU1', 'TRU2', 'TRU3', 'TRU4'],
 'lodeiros_2025_satisfaction': ['SAT1', 'SAT2', 'SAT3'],
 'lodeiros_2025_csr': ['CSR1', 'CR2', 'CRS3'],
 'lodeiros_2025_customer_engagement': ['CEB1', 'CEB2', 'CEB3']}
# (lo, hi) response range per table
RANGES = {'lodeiros_2025_service_quality': (1, 5),
 'lodeiros_2025_trust': (1, 5),
 'lodeiros_2025_satisfaction': (1, 5),
 'lodeiros_2025_csr': (1, 5),
 'lodeiros_2025_customer_engagement': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'BRANCH': 'channel / product multi-select flag (1 or blank)',
 'CALL-CENTRE': 'channel / product multi-select flag (1 or blank)',
 'WEB': 'channel / product multi-select flag (1 or blank)',
 'APP': 'channel / product multi-select flag (1 or blank)',
 'ATM': 'channel / product multi-select flag (1 or blank)',
 'AGENCY': 'channel / product multi-select flag (1 or blank)',
 'WHATSAPP': 'channel / product multi-select flag (1 or blank)',
 'SS.MM': 'channel / product multi-select flag (1 or blank)',
 'E-WALLET': 'channel / product multi-select flag (1 or blank)',
 'BANK ACCOUNT': 'channel / product multi-select flag (1 or blank)',
 'LOAN': 'channel / product multi-select flag (1 or blank)',
 'E-WALLET.1': 'channel / product multi-select flag (1 or blank)',
 'CREDIT CARD': 'channel / product multi-select flag (1 or blank)',
 'INVESTMENTT': 'channel / product multi-select flag (1 or blank)',
 'RESIDENCE': 'residence (geographic, dropped)',
 'LOY1': 'loyalty, a 2-item block (below the 3-item floor)',
 'LOY2': 'loyalty, a 2-item block (below the 3-item floor)'}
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
