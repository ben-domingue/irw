#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.1dm02
# DOI: 10.5061/dryad.1dm02
# Pan, W., Wang, T., Wang, X., Hitchman, G., Wang, L., & Chen, A. (2015). Data from: Identifying the core components of emotional intelligence: evidence from amplitude of low-frequency fluctuations during resting state [Data set]. Dryad. https://doi.org/10.5061/dryad.1dm02
# Data: data.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none for the items; the sheet explains the sex code
# 161 university students in China who took part in a brain imaging study.
# Item text: not shipped -- Wong and Law Emotional Intelligence Scale, no grant; the file has item numbers only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pan_2015_emotional_intelligence")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/4937767/files/EI score.xlsx/content',
        '9515ec5cc6660b4bbc0480e147a9f84eb8c509cb8f476f7dbb6fdbcaf8c0b271'),
}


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
    d = pd.read_excel(raw("data.xlsx"))
    d.columns = [str(c).strip() for c in d.columns]
    d = d[pd.to_numeric(d["number"], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 161
    d["id"] = range(1, 162)
    d["cov_sex"] = d["gender"].map({1: "male", 2: "female"})
    d["cov_age"] = pd.to_numeric(d["age"]).astype("Int64")
    write("pan_2015_emotional_intelligence", d, [f"a{i}" for i in range(1, 17)], [1, 2, 3, 4, 5, 6, 7], ["cov_sex", "cov_age"])


if __name__ == "__main__":
    main()
