#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30995812
# DOI: 10.6084/m9.figshare.30995812
# Iyer, K. (2026). Online Health Literacy and Oral Health Behaviour [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30995812
# Data: ONLINE.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# People answering an online questionnaire; the deposit does not say where. 1 strongly disagree to 5 strongly agree. The item code is the position of the statement.
# Item text: not shipped -- the statements head the columns; they are the eHEALS (Norman & Skinner 2006), on hold in the rights register.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "iyer_2026_ehealth_literacy")
FILES = {
    'ONLINE.xlsx': ('https://ndownloader.figshare.com/files/60774148',
        'c41d815e26e47f613914410f98a724ec6451d073a1450a4d85136f86de7fb330'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw('ONLINE.xlsx'))
    d.columns = [str(c).strip(" |]") for c in d.columns]
    start = list(d.columns).index("I can find useful health resources online")
    items = list(d.columns[start:start + 8])
    d = d.rename(columns={c: f"ehl{i}" for i, c in enumerate(items, 1)})
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["Age in Years"], errors="coerce")
    d["cov_gender"] = d["Gender"].str.strip().str.lower()
    scale = {"strongly disagree": 1, "disagree": 2, "neutral/can't say": 3, "agree": 4, "strongly agree": 5}
    for i in range(1, 9):
        s = d[f"ehl{i}"].str.strip().str.lower().str.replace("\u2019", "'")
        s = s.where(~s.str.startswith("neutral", na=False), "neutral/can't say")
        assert set(s.dropna()) <= set(scale), set(s.dropna())
        d[f"ehl{i}"] = s.map(scale)
    write("iyer_2026_ehealth_literacy", d, [f"ehl{i}" for i in range(1, 9)], [1, 2, 3, 4, 5], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
