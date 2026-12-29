#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0314326
# DOI: 10.1371/journal.pone.0314326
# Paper: Zhou et al. (2025), PLOS ONE 20(2), e0314326.
# Data: journal.pone.0314326.s001.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Family caregivers of patients after coronary bypass surgery in China, 133 people. Family
# Caregiver Self-Efficacy Scale (22 items, 1 "not at all confident" to 5 "complete confidence")
# and General Self-Efficacy Scale (10 items, 1-4).
# The demographic codes have no labels in the file and are not carried.
# Item text: shipped for the caregiver scale (English items of the article's Table 2); not for the GSES
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhou_2025_caregiver_efficacy")
FILES = {
    "journal.pone.0314326.s001.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0314326.s001",
        "26ca6f5c2d576558736bc395435f66648d25d6c54ba0f7875ae28e874bbd9367"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("journal.pone.0314326.s001.xlsx"))
    assert d.shape == (133, 42), d.shape
    d["id"] = range(1, len(d) + 1)
    write("zhou_2025_caregiver_efficacy", d, {f"t{i}": f"t{i}" for i in range(1, 23)}, [1, 2, 3, 4, 5], [])
    write("zhou_2025_gses", d, {f"tt{i}": f"tt{i}" for i in range(1, 11)}, [1, 2, 3, 4], [])


if __name__ == "__main__":
    main()
