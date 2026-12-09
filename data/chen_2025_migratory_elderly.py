#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/rdf57t2bjr
# DOI: 10.17632/rdf57t2bjr.1 (data)
#   Chen Y (2025). Restoration through Landscape: The Impact of Place Attachment on Migratory Elderly [Data set]. Mendeley Data. https://doi.org/10.17632/rdf57t2bjr.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'Migratory elderly in Chengdu.xlsx', Sheet1, 303 respondents, 1-5, codes only; block names from the deposit's
#   composite columns. Item numbers skip Q514, Q521, Q527 and Q542 (not in the deposit). Sheet2 is not used.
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
URL = 'https://data.mendeley.com/public-api/zip/rdf57t2bjr/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Restoration through Landscape The Impact of Place Attachment on Migratory Elderly/Migratory elderly in Chengdu.xlsx'
N_ROWS = 303
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'chen_2025_mig_elderly_landscape_q2': ['Q21', 'Q22', 'Q23', 'Q24', 'Q25', 'Q26', 'Q27', 'Q28', 'Q29'],
 'chen_2025_mig_elderly_coherence': ['Q311', 'Q312', 'Q313'],
 'chen_2025_mig_elderly_legibility': ['Q321', 'Q322', 'Q323'],
 'chen_2025_mig_elderly_complexity': ['Q331', 'Q332', 'Q333'],
 'chen_2025_mig_elderly_mystery': ['Q341', 'Q342', 'Q343', 'Q344'],
 'chen_2025_mig_elderly_being_away': ['Q411', 'Q412', 'Q413'],
 'chen_2025_mig_elderly_fascination': ['Q421', 'Q422', 'Q423'],
 'chen_2025_mig_elderly_compatibility': ['Q431', 'Q432', 'Q433'],
 'chen_2025_mig_elderly_place_identity': ['Q511', 'Q512', 'Q513', 'Q515'],
 'chen_2025_mig_elderly_place_dependence': ['Q522', 'Q523', 'Q524', 'Q525', 'Q526', 'Q528'],
 'chen_2025_mig_elderly_social_bonding': ['Q531', 'Q532', 'Q533', 'Q534'],
 'chen_2025_mig_elderly_nature_bonding': ['Q541', 'Q543', 'Q544']}
# (lo, hi) response range per table
RANGES = {'chen_2025_mig_elderly_landscape_q2': (1, 5),
 'chen_2025_mig_elderly_coherence': (1, 5),
 'chen_2025_mig_elderly_legibility': (1, 5),
 'chen_2025_mig_elderly_complexity': (1, 5),
 'chen_2025_mig_elderly_mystery': (1, 5),
 'chen_2025_mig_elderly_being_away': (1, 5),
 'chen_2025_mig_elderly_fascination': (1, 5),
 'chen_2025_mig_elderly_compatibility': (1, 5),
 'chen_2025_mig_elderly_place_identity': (1, 5),
 'chen_2025_mig_elderly_place_dependence': (1, 5),
 'chen_2025_mig_elderly_social_bonding': (1, 5),
 'chen_2025_mig_elderly_nature_bonding': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Q2av': 'composite score (block mean; matches the items in every row)',
 'Pcoh': 'composite score (block mean; matches the items in every row)',
 'Pl': 'composite score (block mean; matches the items in every row)',
 'Pcom': 'composite score (block mean; matches the items in every row)',
 'Pm': 'composite score (block mean; matches the items in every row)',
 'Pre': 'composite score (block mean; matches the items in every row)',
 'RPb': 'composite score (block mean; matches the items in every row)',
 'RPf': 'composite score (block mean; matches the items in every row)',
 'RPc': 'composite score (block mean; matches the items in every row)',
 'RP': 'composite score (block mean; matches the items in every row)',
 'PApi': 'composite score (block mean; matches the items in every row)',
 'PApd': 'composite score (block mean; matches the items in every row)',
 'PAsb': 'composite score (block mean; matches the items in every row)',
 'PAnb': 'composite score (block mean; matches the items in every row)',
 'PA': 'composite score (block mean; matches the items in every row)',
 'gender': 'demographic / visit code without value labels',
 'age': 'demographic / visit code without value labels',
 'time': 'demographic / visit code without value labels',
 'income': 'demographic / visit code without value labels',
 'edu': 'demographic / visit code without value labels',
 'activity': 'demographic / visit code without value labels',
 'fre': 'demographic / visit code without value labels',
 'T-consumer': 'demographic / visit code without value labels'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Sheet1', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """Q331 and Q512 each hold one 6 on a 1-5 scale (entry errors): set missing."""
    for c in ["Q331", "Q512"]:
        d.loc[d[c] == 6, c] = np.nan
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
