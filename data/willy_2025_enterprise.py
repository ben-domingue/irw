#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30815783
# DOI: 10.6084/m9.figshare.30815783
# Willy, M. (2025). Business Strategy &amp; Performance: Questionnaire and Data [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30815783
# Data: DATA.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: https://ndownloader.figshare.com/files/60172763
# 176 respondents, 54 items. In every scale but governance only the answers 3, 4 and 5 occur.
# Item text: shipped for governance, policy, strategy and performance (English wording of QUESTIONNAIRE.docx, code by code). Not shipped for leadership: the items follow the Multifactor Leadership Questionnaire, which is sold.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "willy_2025_enterprise")
FILES = {
    'DATA.xlsx': ('https://ndownloader.figshare.com/files/60172766',
        'ef76a20eeaa7a981bd256a714194180ada3cdf3018bd20d4fc84fb53811fef98'),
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
    d = pd.read_excel(raw('DATA.xlsx'))
    assert len(d) == 176
    d["id"] = range(1, 177)
    scales = {
        'governance': ['X1.1.1', 'X1.1.2', 'X1.1.3', 'X1.2.1', 'X1.2.2', 'X1.3.1', 'X1.3.2', 'X1.4.1', 'X1.4.2', 'X1.5.1', 'X1.5.2'],
        'leadership': ['X2.1.1', 'X2.1.2', 'X2.1.3', 'X2.2.1', 'X2.2.2', 'X2.2.3', 'X2.2.4', 'X2.3.1', 'X2.3.2', 'X2.3.3', 'X2.4.1', 'X2.4.2', 'X2.4.3', 'X2.4.4'],
        'policy': ['X3.1.1', 'X3.1.2', 'X3.1.3', 'X3.2.1', 'X3.2.2', 'X3.3.1', 'X3.3.2', 'X3.4.1', 'X3.4.2', 'X3.5.1', 'X3.5.2'],
        'strategy': ['Y1.1.1', 'Y1.1.2', 'Y1.1.3', 'Y1.2.1', 'Y1.2.2', 'Y1.2.3', 'Y1.3.1', 'Y1.3.2', 'Y1.3.3'],
        'performance': ['Y2.1.1', 'Y2.1.2', 'Y2.1.3', 'Y2.2.1', 'Y2.2.2', 'Y2.2.3', 'Y2.2.4', 'Y2.3.1', 'Y2.3.2', 'Y2.3.3', 'Y2.4.1', 'Y2.4.2', 'Y2.5.1', 'Y2.5.2', 'Y2.6.1', 'Y2.6.2', 'Y2.7.1', 'Y2.7.2'],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("willy_2025_enterprise_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
