#!/usr/bin/env python3
# Source: https://zenodo.org/records/20277454
# DOI: 10.5281/zenodo.20277454 (data)
#   Mandagie J, Rabiah AS (2026). Data Set of The Impact of Perceived Content Authenticity in Beauty Influencer Marketing on Consumer Engagement and Purchase Intention: The Mediating Role of Ad Attitudes [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20277454
# License: CC BY 4.0 (Zenodo record)
# Data: the record's single xlsx, Sheet1, 393 respondents, 1-5. Only the ad-attitude block (AA, the mediator named
#   in the record title) ships here: the PCA, CE and PI columns equal those of the authors' other deposit (Zenodo
#   19967659), which ships them; rows are in the same order there, so ids align.
# Covariates: none in the file.
# Screens: 211 whole-row duplicates over the 5 AA items alone (repeats expected with 5 items on a 5-point scale); over
#   all 20 columns of the file there are 3, all straightliners (see mandagie_2026_content_authenticity); kept, pinned.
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
URL = 'https://zenodo.org/api/records/20277454/files/Data%20Set%20of%20The%20Impact%20of%20Perceived%20Content%20Authenticity%20in%20Beauty%20Influencer%20Marketing%20on%20Consumer%20Engagement%20and%20Purchase%20Intention_%20The%20Mediating%20Role%20of%20Ad%20Attitudes%20.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 393
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 211
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'mandagie_2026_aa': ['AA1', 'AA2', 'AA3', 'AA4', 'AA5']}
# (lo, hi) response range per table
RANGES = {'mandagie_2026_aa': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'PCA1': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PCA2': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PCA3': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PCA4': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PCA5': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'CE1': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'CE2': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'CE3': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'CE4': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'CE5': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PI1': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PI2': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PI3': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PI4': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)',
 'PI5': 'identical cell for cell to the same column of Zenodo 19967659, shipped there (mandagie_2026_*)'}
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
