#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/t388jbgh6r
# DOI: 10.17632/t388jbgh6r.1 (data)
#   Nguyen T (2023). DATASET: IMPACT OF PLACE ATTACHMENT ON INTENTION TO RETURN MIGRATION [Data set]. Mendeley Data. https://doi.org/10.17632/t388jbgh6r.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'bao qte 2023.sav', 440 respondents, 1-5, codes only (no item or value labels); block names from the
#   record description (natural, social and personal attachment; TPB constructs; return intention).
# Covariates: none carried (demographic codes have no value labels).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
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
URL = 'https://data.mendeley.com/public-api/zip/t388jbgh6r/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'DATASET IMPACT OF PLACE ATTACHMENT ON INTENTION TO RETURN MIGRATION/bao qte 2023.sav'
N_ROWS = 440
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'nguyen_2023_return_natural_attach': ['EPA1', 'EPA2', 'EPA3', 'EPA4', 'EPA5'],
 'nguyen_2023_return_social_attach': ['SPA1', 'SPA2', 'SPA3', 'SPA4'],
 'nguyen_2023_return_personal_attach': ['PPA1', 'PPA2', 'PPA3', 'PPA4', 'PPA5', 'PPA6', 'PPA7', 'PPA8'],
 'nguyen_2023_return_pbc': ['PBC1', 'PBC2', 'PBC3'],
 'nguyen_2023_return_attitude': ['ATT1', 'ATT2', 'ATT3', 'ATT4'],
 'nguyen_2023_return_intention': ['RMI1', 'RMI2', 'RMI3']}
# (lo, hi) response range per table
RANGES = {'nguyen_2023_return_natural_attach': (1, 5),
 'nguyen_2023_return_social_attach': (1, 5),
 'nguyen_2023_return_personal_attach': (1, 5),
 'nguyen_2023_return_pbc': (1, 5),
 'nguyen_2023_return_attitude': (1, 5),
 'nguyen_2023_return_intention': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'sex': 'demographic code without value labels',
 'nganhhoc': 'demographic code without value labels',
 'thunhap': 'demographic code without value labels',
 'noisinh': 'demographic code without value labels',
 'bomeodau': 'demographic code without value labels',
 'anhchiodau': 'demographic code without value labels',
 'khoangcach': 'demographic code without value labels'}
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
