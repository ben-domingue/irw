#!/usr/bin/env python3
# Source: https://zenodo.org/records/22260237
# DOI: 10.5281/zenodo.22260237
# Chowdhury, K. A. J., Lamia, K. N., Zaman, O., Das, N., Fairose, R., & Hridoy, R. H. (2026). Survey Dataset of Psychometric Determinants and Gaming Addiction Among Female Players of Bangladesh [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22260237
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: dataset_codebook.pdf
# 131 female players of video games in Bangladesh. 1 never to 5 very often. The blocks are those of the questionnaire; the statements under depression, social anxiety and loneliness ask about playing.
# Item text: shipped for the first three blocks (dataset_codebook.pdf). Not shipped for game addiction, whose questions follow the Game Addiction Scale (Lemmens et al. 2009)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chowdhury_2026_gaming")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/22260237/files/dataset_V1.csv/content',
        '91be7f64d3b73702fcb6f6659df3308340b873d36ff126df50bd01ccf7b3a6fe'),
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
    d = pd.read_csv(raw("data.csv"))
    assert d.shape == (131, 29)
    cols = list(d.columns)
    d["id"] = range(1, 132)
    for name, a, b in (("depression", 0, 5), ("social_anxiety", 5, 8), ("loneliness", 8, 12), ("addiction", 12, 29)):
        write("chowdhury_2026_gaming_" + name, d, cols[a:b], [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
