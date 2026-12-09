#!/usr/bin/env python3
# Source: https://zenodo.org/records/19440902
# DOI: 10.5281/zenodo.19440902 (data)
#   Wong T, Meivitawanli B (2026). Survey Dataset - The Intention-Behavior Gap in Sustainable Consumption An Analysis of the Inhibitors to Sustainable Consumption in Indonesia [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19440902
# License: CC BY 4.0 (Zenodo record)
# Data: the deposit's single CSV, 321 respondents, codes only, 1-5. Block names from the record description
#   (ENK environmental knowledge, PAI perception of AI-driven personalization, GTR green trust, GPI green purchase
#   intention, GPB green purchase behavior).
# Cleaning: one cell GTR2 = 6 (row 53; every other GTR2 value 1-5) set missing as a data-entry error.
# Screens: whole-row duplicates over the 29 items pinned below (0); no straightliners; no timestamp column.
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
URL = 'https://zenodo.org/api/records/19440902/files/Survey%20Dataset%20-%20The%20Intention-Behavior%20Gap%20in%20Sustainable%20Consumption%20An%20Analysis%20of%20the%20Inhibitors%20to%20Sustainable%20Consumption%20in%20Indonesia.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 321
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'wong_2026_environmental_knowledge': ['ENK1', 'ENK2', 'ENK3'],
 'wong_2026_ai_personalization': ['PAI1',
                                  'PAI2',
                                  'PAI3',
                                  'PAI4',
                                  'PAI5',
                                  'PAI6',
                                  'PAI7',
                                  'PAI8',
                                  'PAI9',
                                  'PAI10',
                                  'PAI11',
                                  'PAI12'],
 'wong_2026_green_trust': ['GTR1', 'GTR2', 'GTR3', 'GTR4', 'GTR5'],
 'wong_2026_green_purchase_intention': ['GPI1', 'GPI2', 'GPI3', 'GPI4', 'GPI5'],
 'wong_2026_green_purchase_behavior': ['GPB1', 'GPB2', 'GPB3', 'GPB4']}
# (lo, hi) response range per table
RANGES = {'wong_2026_environmental_knowledge': (1, 5),
 'wong_2026_ai_personalization': (1, 5),
 'wong_2026_green_trust': (1, 5),
 'wong_2026_green_purchase_intention': (1, 5),
 'wong_2026_green_purchase_behavior': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'wong_2026_green_trust': [6]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{'sep': ';'})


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
