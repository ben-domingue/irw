#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/DATA_xls/28106393
# DOI: 10.6084/m9.figshare.28106393
# Liu, S., Cheon, Y., Lee, J. Y., Wang, M., & Liu, N. (2025). A study on innovation resistance of artificial intelligence voice assistants based on privacy infringement and risk perception. PLOS ONE, 20(4), e0320431. https://doi.org/10.1371/journal.pone.0320431
# Data: DATA.xls
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers of 8 are dropped.
# 1 later row that repeats the whole of an earlier row is dropped.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liu_2025_voice")
FILES = {
    'DATA.xls': ('https://ndownloader.figshare.com/files/51410000',
        '395811638a1afe536828599e9f8eb27191fda085a3dbc9b549ca8058e87007a9'),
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
    d = pd.read_excel(raw('DATA.xls'))
    assert len(d) == 419
    items = sorted(set([f"Anthropomorphism{i}" for i in range(1, 5)]) | set([f"Informational{i}" for i in range(1, 4)]) | set([f"Privacy{i}" for i in range(1, 7)]) | set([f"Innovationresistance{i}" for i in range(1, 4)]) | set([f"Riskperception{i}" for i in range(1, 5)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 418
    d["id"] = range(1, 419)
    covs = []
    write("liu_2025_voice_anthropomorphism", d, [f"Anthropomorphism{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("liu_2025_voice_informational", d, [f"Informational{i}" for i in range(1, 4)], list(range(1, 8)), covs)
    write("liu_2025_voice_privacy", d, [f"Privacy{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("liu_2025_voice_resistance", d, [f"Innovationresistance{i}" for i in range(1, 4)], list(range(1, 8)), covs)
    write("liu_2025_voice_risk", d, [f"Riskperception{i}" for i in range(1, 5)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
