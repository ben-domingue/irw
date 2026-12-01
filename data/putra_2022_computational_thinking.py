#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/mczmw36h3r
# DOI: 10.17632/mczmw36h3r (data)
#   Putra ZH (2022). Data Gender in Computational Thinking [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: Data CT .xlsx, 120 fifth-grade students, 22 computational-thinking tasks scored 0/1 (T1-T22), grouped by the
#   sheet's second header row into decomposition (T1-5), algorithm (T6-9), pattern recognition (T10-15) and
#   abstraction (T16-22); one table. `Name` holds pseudonymous codes S1..S120 and is the id.
# Covariates: gender as deposited (1/2, no labels in the deposit).
# Screens: 14 whole-row duplicates over the 22 binary tasks + gender -- identical score patterns between
#   children, expected for 0/1 tasks; not repeat submissions. Pinned.
# PII: none (names already replaced by codes).
# Item text: not shipped -- the tasks are not in the deposit.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://data.mendeley.com/public-files/datasets/mczmw36h3r/files/aefa5f54-3db4-4f67-ab13-b2a457cb7099/file_downloaded"
N_ROWS = 120
EXPECTED_DUP_ROWS = 14
ID_COL = "Name"
BLOCKS = {"putra_2022_computational_thinking": [f"T{i}" for i in range(1, 23)]}
RANGES = {"putra_2022_computational_thinking": (0, 1)}
COVS = {"Gender": "cov_gender"}
COV_FUNCS = {}
NOT_CARRIED = {"No": "row number"}
DIMS = {"Decomposition": "T1", "Algorithm": "T6", "Pattern recognition": "T10", "Abstraction": "T16"}


def load(content):
    x = pd.read_excel(io.BytesIO(content), header=None)
    # row 0 blank; row 1: No / Name / Gender and each dimension's name over its first task; row 2: T1..T22
    assert x.iloc[0].isna().all()
    top, codes = x.iloc[1], x.iloc[2]
    assert list(top[:3]) == ["No", "Name", "Gender"] and list(codes[3:]) == [f"T{i}" for i in range(1, 23)]
    for dim, t in DIMS.items():
        assert top[list(codes).index(t)] == dim
    d = x.iloc[3:].copy()
    d.columns = list(top[:3]) + list(codes[3:])
    d = d.dropna(how="all")
    for c in ["Gender"] + [f"T{i}" for i in range(1, 23)]:
        d[c] = pd.to_numeric(d[c], errors="raise")
    return d.reset_index(drop=True)


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
