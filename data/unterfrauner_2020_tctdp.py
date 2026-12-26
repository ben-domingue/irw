#!/usr/bin/env python3
# Source: https://zenodo.org/records/4058416
# DOI: 10.5281/zenodo.4058416
# Unterfrauner (2020). Creativity test results from TDS-Z (engl: TCT-DP) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.4058416
# Data: CreativityZenodo.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 633 children aged 6 to 17 in ten European countries, before (wave 1) and after (wave 2) the DOIT maker programme.
# Test for Creative Thinking - Drawing Production: a drawing scored on 14 criteria, 0-6; the scorer's points are resp. Criteria are items, codes as in the file
# without Pre/Post. Zf is points for speed, missing for about 40 percent. The file's total is the sum of the other 13.
# The file's ID is used for two different children in some cases (other age, other scores), so id is the row number. Country code 6 has no label and is left blank.
# Item text: not shipped -- German names of the scoring criteria are in the variable labels; no value labels on items; the TCT-DP is a commercial test.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "unterfrauner_2020_tctdp")
FILES = {
    'CreativityZenodo.sav': ('https://zenodo.org/api/records/4058416/files/CreativityZenodo.sav/content',
        'b2d547d578080c1fe7c729d0588710e45fa259614bfbb5a00c39abbaf2afe6d2'),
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
    d, _ = pyreadstat.read_sav(raw("CreativityZenodo.sav"))
    assert len(d) == 633
    d["id"] = range(1, 634)
    d["cov_age"] = d["Age"]
    d["cov_gender_code"] = pd.to_numeric(d["Gender"], errors="coerce")
    d["cov_disability"] = d["Disability"].map({0: "no", 1: "yes"})
    d["cov_country"] = d["Country"].map({1: "Austria", 2: "Denmark", 3: "Germany", 4: "Serbia", 5: "Belgium", 7: "Slovenia", 8: "Netherlands", 9: "Spain", 10: "Croatia"})
    d["cov_hours_attended"] = d["AttendHours"]
    crit = [c[3:] for c in d.columns if c.startswith("Pre") and "TSD" not in c]
    assert len(crit) == 14
    covs = ["cov_age", "cov_gender_code", "cov_disability", "cov_country", "cov_hours_attended"]
    long = pd.concat([d[["id"] + covs + [p + c for c in crit]].rename(columns={p + c: c for c in crit}).assign(wave=w) for w, p in ((1, "Pre"), (2, "Post"))],
                     ignore_index=True)
    write("unterfrauner_2020_tctdp", long, crit, list(range(7)), ["wave"] + covs)


if __name__ == "__main__":
    main()
