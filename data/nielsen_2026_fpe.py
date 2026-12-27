#!/usr/bin/env python3
# Source: https://zenodo.org/records/22079932
# DOI: 10.5281/zenodo.22079932
# Nielsen, T., Headley, B., & Larsen, G. (2026). Expansion of the Field Practice Experience Scales (FPE-DK) to a Long Form to Improve Targeting to the Student Teacher Population. PLOS ONE, 8(4), 66. https://doi.org/10.3390/psycholint8040066
# Data: FPE-DK_long_form_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Field Practice Experience questionnaire, long form (FPE-DK-long). Answers are 0 (no) and 1 (yes); blanks are missing. The article splits each scale into 17 items on instruction and 8 on collaboration.
# Item text: not shipped -- the file has item codes only; the wording belongs to the FPE instrument and its Danish adaptation, no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nielsen_2026_fpe")
FILES = {
    'FPE-DK_long_form_data.csv': ('https://zenodo.org/api/records/22079932/files/FPE-DK%20long%20form%20data.csv/content',
        'a5c2d4bda14e560e5cb3c781a6e84fedaf6e9fc936cc23dd7524b31118a3e6bb'),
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
    d = pd.read_csv(raw('FPE-DK_long_form_data.csv'), sep=";")
    d = d.apply(lambda s: pd.to_numeric(s, errors="coerce"))
    assert len(d) == 305
    d["id"] = range(1, 306)
    d["cov_gender"] = d["Gender"].map({1: 'female', 2: 'male'})
    d["cov_age_band"] = d["Age"].map({1: '24 or younger', 2: '25 or older'})
    d["cov_campus"] = d["Campus"].map({1: 'A', 2: 'B'})
    d["cov_program"] = d["Tprog"].map({1: 'ordinary', 2: 'other'})
    d["cov_practice_level"] = d["Plevel"]
    covs = ['cov_gender', 'cov_age_band', 'cov_campus', 'cov_program', 'cov_practice_level']
    write("nielsen_2026_fpe_observation", d, [f"o{i}" for i in range(1, 26)], list(range(0, 2)), covs)
    write("nielsen_2026_fpe_own_practice", d, [f"p{i}" for i in range(1, 26)], list(range(0, 2)), covs)
    write("nielsen_2026_fpe_feedback", d, [f"f{i}" for i in range(1, 26)], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
