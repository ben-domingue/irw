#!/usr/bin/env python3
# Source: https://zenodo.org/records/23921292
# DOI: 10.5281/zenodo.23921292 (data)
#   Budi BO, Natalia N (2026). Survey Dataset: How Egoistic, Altruistic, and Biospheric Concerns Shape Pro-Environmental Self-Identity and Sustainable Consumption Intention [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23921292
# License: CC BY 4.0 (Zenodo record)
# Data: Survey Dataset.csv, 260 rows, 23 items 1-7. Block order and names from the record description (egoistic,
#   altruistic, biospheric concern; pro-environmental self-identity with two negatively worded items; sustainable
#   consumption intention). Item codes are assigned here by position; the headers hold the Indonesian wording.
# Covariates: gender, age band, education, income band, purchase frequency (Indonesian text as deposited).
# Screens: 2 whole-row duplicates over items + covariates: one straightliner pair and one near-straight pair (two values); kept, pinned.
# PII: domicile (open text) dropped.
# Item text: not shipped -- cheap later: the CSV headers are the Indonesian item wording, in code order.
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
URL = 'https://zenodo.org/api/records/23921292/files/Survey%20Dataset.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 248
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = None
COVS = {'gender': 'cov_gender',
 'age_band': 'cov_age_band',
 'education': 'cov_education',
 'income': 'cov_income_band',
 'purchase_freq': 'cov_purchase_frequency'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'budi_2026_egoistic_concern': ['EGO1', 'EGO2', 'EGO3', 'EGO4'],
 'budi_2026_altruistic_concern': ['ALT1', 'ALT2', 'ALT3', 'ALT4', 'ALT5', 'ALT6'],
 'budi_2026_biospheric_concern': ['BIO1', 'BIO2', 'BIO3', 'BIO4'],
 'budi_2026_pro_env_self_identity': ['PESI1', 'PESI2', 'PESI3', 'PESI4'],
 'budi_2026_sustainable_consumption_int': ['SCI1', 'SCI2', 'SCI3', 'SCI4', 'SCI5']}
# (lo, hi) response range per table
RANGES = {'budi_2026_egoistic_concern': (1, 7),
 'budi_2026_altruistic_concern': (1, 7),
 'budi_2026_biospheric_concern': (1, 7),
 'budi_2026_pro_env_self_identity': (1, 7),
 'budi_2026_sustainable_consumption_int': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'consent': 'consent (constant)',
 'confidentiality': 'consent (constant)',
 'domicile': 'domicile (open text, geographic, dropped)',
 'practices': 'multi-response free list'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


CODES = ['consent', 'confidentiality', 'gender', 'age_band', 'education', 'income', 'domicile', 'purchase_freq', 'practices', 'EGO1', 'EGO2', 'EGO3', 'EGO4', 'ALT1', 'ALT2', 'ALT3', 'ALT4', 'ALT5', 'ALT6', 'BIO1', 'BIO2', 'BIO3', 'BIO4', 'PESI1', 'PESI2', 'PESI3', 'PESI4', 'SCI1', 'SCI2', 'SCI3', 'SCI4', 'SCI5']


def prep(d):
    """headers are the Indonesian item wording; renamed by position to the codes above (record description order:
    consent x2, demographics x5, screening x2, egoistic 4, altruistic 6, biospheric 4, self-identity 4, intention 5).
    The 12 respondents screened out (no sustainable-food purchase) have no item answers and are dropped (260 -> 248)."""
    assert len(d.columns) == len(CODES)
    d.columns = CODES
    items = CODES[9:]
    return d[d[items].notna().any(axis=1)].reset_index(drop=True)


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
