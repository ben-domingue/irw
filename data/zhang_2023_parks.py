#!/usr/bin/env python3
# Source: https://figshare.com/articles/journal_contribution/_tourist_sav/23295461
# DOI: 10.6084/m9.figshare.23295461
# Zhang, Q., Sun, H., Peng, X., & Lin, Q. (2023). Who behaves more pro-environmental in the national parks: A comparison of the tourist and the hiker. PLOS ONE, 18(6), e0287227. https://doi.org/10.1371/journal.pone.0287227
# Data: _tourist_.sav, _hiker_.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 454 tourists and 466 hikers in the Wuyishan national park, China (cov_study). All items 1 to 5. The file's other columns are changed copies of the same scores.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhang_2023_parks")
FILES = {
    '_tourist_.sav': ('https://ndownloader.figshare.com/files/41061818',
        'bc300b5a9ce9e60fa031a777ee8391f522145dad8f8729aea446123114c9535a'),
    '_hiker_.sav': ('https://ndownloader.figshare.com/files/41061839',
        '0bbb3d2d7adc56c4f0bfc70c50303117dae3e00d3eb66b9640e17eae85a9b767'),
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
    parts = []
    for name in sorted(FILES):
        x = pd.read_spss(raw(name), convert_categoricals=False)
        x["cov_study"] = "hiker" if "hiker" in name else "tourist"
        assert len(x) == (466 if "hiker" in name else 454)
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    d["id"] = range(1, 921)
    for table, prefix, n in (("attitude", "ATT", 4), ("norm", "SN", 3), ("control", "PBC", 3), ("intention", "BI", 3), ("personal_norm", "PN", 3), ("responsibility", "AR", 3), ("awareness", "AC", 3)):
        write("zhang_2023_parks_" + table, d, [f"{prefix}{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], ["cov_study"])


if __name__ == "__main__":
    main()
