#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.21181078
# DOI: 10.6084/m9.figshare.21181078
# Indrayanti, I., & Ulfia, N. (2022). Item Questionnaire and Result test [Data set]. figshare. https://doi.org/10.6084/m9.figshare.21181078
# Data: Questionnaire_result.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# 153 employees. The columns that end in .1 are team means and are not used. The seven culture items whose code ends in R were turned around by the depositors and are kept as stored.
# Item text: not shipped -- the questionnaire file gives English wording of published scales (Janssen; Authentic Leadership Questionnaire, sold by Mind Garden).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "indrayanti_2022_work")
FILES = {
    'Questionnaire_result.xlsx': ('https://ndownloader.figshare.com/files/37557586',
        '3043f12fc75f1e387a759d20caa7ce4960353179cef50f1dffef086207394f6c'),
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
    d = pd.read_excel(raw('Questionnaire_result.xlsx'))
    assert len(d) == 153
    d["id"] = range(1, 154)
    scales = {
        'innovative': [f"IWB{i}" for i in range(1, 10)],
        'authentic': [f"AL{i}" for i in range(1, 17)],
        'culture': ['OC1', 'OC3', 'OC4', 'OC7', 'OC8', 'OC9', 'OC10', 'OC12', 'OC13', 'OC15', 'OC16', 'OC17', 'OC18', 'OC19', 'OC20', 'OC21', 'OC22', 'OC25', 'OC26', 'OC27', 'OC28', 'OC2R', 'OC5R', 'OC6R', 'OC11R', 'OC14R', 'OC23R', 'OC24R'],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("indrayanti_2022_work_" + name, d, items, list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
