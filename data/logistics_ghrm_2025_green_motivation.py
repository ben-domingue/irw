#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/Z8QWQG
# DOI: 10.7910/DVN/Z8QWQG (data)
#   anonymous Pr (2025). Replication Data for: Do Green Motivations Matter in the Relationship Between Green Human Resource Management and Sustainable Performance [Data set]. Dataverse. https://doi.org/10.7910/DVN/Z8QWQG
# License: CC0 1.0 (Dataverse record)
# Data: Data.csv, 336 respondents, 1-5, codes only. The record title names green HRM, green motivations and
#   sustainable performance; block letters are read by their usual GHRM expansions where the code is standard and
#   left as codes otherwise.
# Screens: 15 whole-row duplicates: 16 straightliners (one value on every item) in two value groups, plus one pair with a
#   varied pattern; kept, pinned.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/11084973?format=original'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 336
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 15
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'logistics_ghrm_2025_sust_performance': ['SP1', 'SP2', 'SP3', 'SP4', 'SP5', 'SP6', 'SP7'],
 'logistics_ghrm_2025_gca': ['GCA1', 'GCA2', 'GCA3', 'GCA4'],
 'logistics_ghrm_2025_green_motivation': ['GM1', 'GM2', 'GM3'],
 'logistics_ghrm_2025_gtd': ['GTD1', 'GTD2', 'GTD3', 'GTD4'],
 'logistics_ghrm_2025_gpa': ['GPA1', 'GPA2', 'GPA3'],
 'logistics_ghrm_2025_gcr': ['GCR1', 'GCR2', 'GCR3', 'GCR4'],
 'logistics_ghrm_2025_gee': ['GEE1', 'GEE2', 'GEE3'],
 'logistics_ghrm_2025_gil': ['GIL1', 'GIL2', 'GIL3'],
 'logistics_ghrm_2025_goc': ['GOC1', 'GOC2', 'GOC3']}
# (lo, hi) response range per table
RANGES = {'logistics_ghrm_2025_sust_performance': (1, 5),
 'logistics_ghrm_2025_gca': (1, 5),
 'logistics_ghrm_2025_green_motivation': (1, 5),
 'logistics_ghrm_2025_gtd': (1, 5),
 'logistics_ghrm_2025_gpa': (1, 5),
 'logistics_ghrm_2025_gcr': (1, 5),
 'logistics_ghrm_2025_gee': (1, 5),
 'logistics_ghrm_2025_gil': (1, 5),
 'logistics_ghrm_2025_goc': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    d = d.rename(columns=lambda c: str(c).replace("\ufeff", "").strip())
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
