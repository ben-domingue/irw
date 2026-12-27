#!/usr/bin/env python3
# Source: https://zenodo.org/records/25129217
# DOI: 10.5281/zenodo.25129217
# Hudson, C. (2026). Data and code for: Differential malleability of alexithymia components during cognitive behavioral therapy for acute psychiatric illnesses [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25129217
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 260 patients with acute psychiatric illness, before (wave 1) and after (wave 2) a cognitive behavioural therapy programme (treat = 1) or a waiting period (0). Answers run from 0 to 6 as in the file.
# Item text: not shipped -- the file has item codes only; the Perth Alexithymia Questionnaire is a published scale
# PII: record numbers of the clinic and time stamps (replaced or left out); no names or birth dates.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hudson_2026_paq")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/25129217/files/data.csv/content',
        'f7edc2e44c2263135db7dc93f308b26e045af1ad1d06f35e00cc4f305dfb8a34'),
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
    assert len(d) == 260
    d["id"] = range(1, 261)
    d["treat"] = d["group"].map({"Treatment": 1, "Waitlist": 0})
    items = [f"paq_{i}" for i in range(1, 25)]
    parts = [d[["id", "treat"]].assign(wave=w, **{c: d[c + s] for c in items}) for w, s in ((1, ""), (2, "_t2"))]
    write("hudson_2026_paq", pd.concat(parts, ignore_index=True), items, list(range(7)), ["wave", "treat"])


if __name__ == "__main__":
    main()
