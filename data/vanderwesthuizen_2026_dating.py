#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35239861
# DOI: 10.6084/m9.figshare.35239861
# van der Westhuizen, L. (2026). Brand experience of online dating users [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35239861
# Data: BE_ODA_Data_Anonymised.xlsx
# License: CC BY 4.0 (DataCite record of the deposit)
# Codebook: none
# 337 people, asked about their favourite app. 1 strongly disagree to 7 strongly agree; for the similarity items 1 not at all to 7 very much. The item is the question number at the start of the heading.
# The answers are text that starts with the number; the number is kept.
# The data set's DataCite record gives CC BY 4.0.
# Item text: not shipped -- the headings carry the wording; brand experience is the published scale of Brakus et al. (2009), the other three look adapted from published scales, and no grant was found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vanderwesthuizen_2026_dating")
FILES = {
    'BE_ODA_Data_Anonymised.xlsx': ('https://ndownloader.figshare.com/files/72319960',
        '12da70447ae297cd1faff7ce91b822c48b976953b1c7673093ff73c1cc1ca6e0'),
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
    d = pd.read_excel(raw('BE_ODA_Data_Anonymised.xlsx'), header=1)
    names = {c: re.match(r"[BCD]\d\.\d+", str(c)).group() for c in d.columns if re.match(r"[BCD]\d\.\d+\s", str(c))}
    d = d.rename(columns=names)
    for c in names.values():
        d[c] = pd.to_numeric(d[c].astype(str).str.extract(r"^(\d)")[0])
    assert len(d) == 337
    d["id"] = range(1, 338)
    d["cov_birth_year"] = pd.to_numeric(d.iloc[:, 50], errors="coerce").where(lambda x: x.between(1930, 2010)).astype("Int64")
    d["cov_gender"] = d.iloc[:, 51].str.lower()
    scales = {
        'brand_experience': [f"B5.{i}" for i in range(1, 13)],
        'user_similarity': [f"C1.{i}" for i in range(1, 4)],
        'authenticity': [f"D1.{i}" for i in range(1, 5)],
        'uniqueness': [f"D2.{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_birth_year', 'cov_gender', 'cov_repeated_row']
    for name, items in scales.items():
        write("vanderwesthuizen_2026_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
