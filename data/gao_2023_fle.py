#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.23702625
# DOI: 10.6084/m9.figshare.23702625
# Gao, M. (2023). foreign language enjoyment (FLE) [Data set]. figshare. https://doi.org/10.6084/m9.figshare.23702625
# Data: final-1276_LPAgraph-totalnoblank.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1,276 foreign language learners in China. Foreign language enjoyment, 11 items, 1-5: private (FLEP), teacher (FLET), atmosphere (FLEA).
# The same author's later deposit 10.6084/m9.figshare.25804843 holds 1,260 of these rows with the same answers and scores, so only this file is used.
# The mean, total and latent class columns are left out. Many respondents give one answer to all items of a block.
# cov_completion_time_s is the time for the whole questionnaire.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gao_2023_fle")
FILES = {
    'final-1276_LPAgraph-totalnoblank.sav': ('https://ndownloader.figshare.com/files/41599464',
        '5c6131287a2aa546a76b589b9dcd3d5661fcfdfaf7a41e7d5029a7734b420ff4'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("final-1276_LPAgraph-totalnoblank.sav"))
    assert len(d) == 1276
    d = d.copy()
    d["id"] = range(1, 1277)
    d["cov_language_score"] = d["x"]
    d["cov_completion_time_s"] = d["totalseconds"]
    items = [f"FLEP{i}" for i in range(1, 6)] + [f"FLE{b}{i}" for b in "TA" for i in range(1, 4)]
    write("gao_2023_fle", d, items, [1, 2, 3, 4, 5], ["cov_language_score", "cov_completion_time_s"])


if __name__ == "__main__":
    main()
