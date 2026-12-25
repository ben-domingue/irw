#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30944546.v1
# DOI: 10.6084/m9.figshare.30944546.v1
# Paper: Villarreal-Zegarra (2025), Spanish Versions of the 32-Item Hypomania Checklist (HCL-32) and the Mood Disorder Questionnaire (MDQ) for bipolar disorder in Outpatients, figshare.
# Data: Database.xlsx
# License: CC BY 4.0 (DataCite record of the figshare DOI)
# Codebook: none
# 370 outpatients of a mental health clinic in Lima, Peru. Hypomania Checklist (32 items, 0/1) and
# Mood Disorder Questionnaire (13 items, 0/1).
# Diagnosis codes are not carried; sex and other background columns have no key.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "villarrealzegarra_2025_hypomania")
FILES = {
    "Database.xlsx": ("https://ndownloader.figshare.com/files/60594677",
        "afd3876131f1bde59fe74dea32326d7534a72639487d5f6e899c3cc4e414c0db"),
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
    d = pd.read_excel(raw("Database.xlsx"), header=2)                 # third row holds the short column names
    assert d.shape == (370, 66), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Edad"]
    hcl = {c: c for c in d.columns if re.fullmatch(r"hcl\d+", str(c))}
    mdq = {c: c for c in d.columns if re.fullmatch(r"mdq\d+", str(c))}
    assert (len(hcl), len(mdq)) == (32, 13), list(d.columns)
    write("villarrealzegarra_2025_hcl32", d, hcl, [0, 1], ["cov_age"])
    write("villarrealzegarra_2025_mdq", d, mdq, [0, 1], ["cov_age"])


if __name__ == "__main__":
    main()
