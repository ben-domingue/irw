#!/usr/bin/env python3
# Source: https://zenodo.org/records/18279654
# DOI: 10.5281/zenodo.18279654 (data)
#   Das P (2025). Learners' Satisfaction in Blended Learning Scale (LSBLS) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18279654
# License: CC BY 4.0 (Zenodo record)
# Data: LSBLS.xlsx, Sheet1, 210 students, 22 items 1-5 in five sub-blocks (CM 5, IN 3, LP 3, TS 6, EP 5; the record
#   does not expand the codes). Shipped as one table, the scale the record names. Sheet2 repeats the sub-block totals.
# Covariates: gender, age, family type, stream, semester, education level, BL duration, internet and device access (deposited codes).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: residence dropped (geographic).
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
URL = 'https://zenodo.org/api/records/18279654/files/LSBLS.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 210
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'gender': 'cov_gender',
 'age': 'cov_age',
 'family_type': 'cov_family_type',
 'stream': 'cov_stream',
 'semester': 'cov_semester',
 'education_level': 'cov_education',
 'bl_duration': 'cov_bl_duration',
 'internet_access': 'cov_internet_access',
 'device_access': 'cov_device_access'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'das_2025_lsbls': ['CM1',
                    'CM2',
                    'CM3',
                    'CM4',
                    'CM5',
                    'IN1',
                    'IN2',
                    'IN3',
                    'LP1',
                    'LP2',
                    'LP3',
                    'TS1',
                    'TS2',
                    'TS3',
                    'TS4',
                    'TS5',
                    'TS6',
                    'EP1',
                    'EP2',
                    'EP3',
                    'EP4',
                    'EP5']}
# (lo, hi) response range per table
RANGES = {'das_2025_lsbls': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'residence': 'residence (urban/rural code, geographic, dropped)',
 'CM Total': 'composite',
 'IN Total': 'composite',
 'LP Total': 'composite',
 'TS Total': 'composite',
 'EP Total': 'composite',
 'Total': 'composite'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Sheet1', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


COVN = ["residence", "gender", "age", "family_type", "stream", "semester", "education_level", "bl_duration", "internet_access", "device_access"]


def prep(d):
    """the ten covariate headers are Bengali + English; renamed by position. 'CM 1' -> CM1."""
    d = d.rename(columns={c: n for c, n in zip(d.columns[:10], COVN)})
    return d.rename(columns={"CM 1": "CM1"})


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
