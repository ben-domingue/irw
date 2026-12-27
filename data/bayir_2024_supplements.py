#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fnut.2023.1305964.s001
# DOI: 10.3389/fnut.2023.1305964.s001
# Bayır, T., Çam, S., & Tuna, M. F. (2024). Does knowledge and concern regarding food supplement safety affect the behavioral intention of consumers? An experimental study on the theory of planned behavior [Data set]. Frontiers. https://doi.org/10.3389/fnut.2023.1305964.s001
# Data: Data_Sheet_1.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the first two lines of the sheet give wording and item code
# 327 consumers in Turkey answered in words, given here as 1 (strongly disagree) to 5 (strongly agree) with undecided as 3. The item codes stand in the second line of the sheet. The first columns (sociodemographic codes without a key and the list of supplements used) are not used.
# Item text: shipped for attitude, norms and intention (the column headings, in English as deposited); not shipped for health consciousness, safety knowledge and safety concern, which are published items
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bayir_2024_supplements")
FILES = {
    'Data_Sheet_1.xlsx': ('https://ndownloader.figshare.com/files/43948980',
        '4733f013ff61424a5fc267c0aacd0a0e9c667fc9827e2c500654c969d6bc79e9'),
}

AGREE = {"strongly disagree": 1, "disagree": 2, "undecided": 3, "agree": 4, "strongly agree": 5}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("Data_Sheet_1.xlsx"))
    codes = [str(x) for x in d.iloc[0]]
    d = d.iloc[1:].reset_index(drop=True)
    d.columns = codes
    assert len(d) == 327
    d["id"] = range(1, len(d) + 1)
    for name, code, k in (("health_consciousness", "HC", 5), ("safety_knowledge", "FSK", 4), ("safety_concern", "FSC", 3), ("attitude", "Att", 4), ("norms", "SN", 3), ("intention", "BI", 3)):
        items = [f"{code}{i}" for i in range(1, k + 1)]
        for c in items:
            d[c] = d[c].map(lambda v: AGREE[str(v).strip().lower()] if pd.notna(v) else None)
        write("bayir_2024_" + name, d, items, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
