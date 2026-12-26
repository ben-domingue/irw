#!/usr/bin/env python3
# Source: https://zenodo.org/records/25578346
# DOI: 10.5281/zenodo.25578346
# Rose, C., Niedtfeld, I., Zawischa, S., Schellhaas, S., Markheiser, S., Meier, M., & Hepp, J. (2026). Data, Code and Output for: "An experimental investigation of affective and autonomic responding to interpersonal feedback from strangers and close others in personality pathology" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25578346
# Data: data_IPlab2312.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/25578346/files/analysis_zenodo.R/content
# Adults in Germany, 122 people. Inventory of Interpersonal Problems, 64 items (IP), 1-5; Personality Inventory for DSM-5, short form, 100 items (PID), 1-4; social support, 14 items (SU), 1-5; answers as given.
# Columns ending in _co come from the close other who took part and are left out: the deposit does not say whom they describe.
# Interview ratings, diagnoses and physiology are left out.
# Item text: not shipped -- item numbers only; needs the published scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rose_2026_personality_pathology")
FILES = {
    'data_IPlab2312.csv': ('https://zenodo.org/api/records/25578346/files/data_IPlab2312.csv/content',
        'b7eff21040f1334c7e12aac945f74a407e76848b17ae7a74a169d648bae591ad'),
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
    d = pd.read_csv(raw("data_IPlab2312.csv"))
    assert len(d) == 122 and d["code"].is_unique
    d["id"] = range(1, 123)
    d["cov_age"] = d["age"]
    own = [c for c in d.columns if not c.endswith("_co")]
    write("rose_2026_iip64", d, [c for c in own if c.startswith(("IP01_", "IP02_"))], [1, 2, 3, 4, 5], ["cov_age"])
    write("rose_2026_pid5_sf", d, [c for c in own if c.startswith("PID_")], [1, 2, 3, 4], ["cov_age"])
    write("rose_2026_social_support", d, [c for c in own if c.startswith("SU01_")], [1, 2, 3, 4, 5], ["cov_age"])


if __name__ == "__main__":
    main()
