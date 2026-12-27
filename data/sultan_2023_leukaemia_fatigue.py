#!/usr/bin/env python3
# Source: https://doi.org/10.5683/sp3/wlahqq
# DOI: 10.5683/sp3/wlahqq
# Sultan, S. (2023). Dataset for the study: Contribution of Fatigue to Cognitive Dysfunction in Childhood Acute Lymphoblastic Leukemia Survivors [Data set]. Borealis. https://doi.org/10.5683/sp3/wlahqq
# Data: data.sav
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: variable labels of the data file
# 285 survivors of childhood leukaemia in Canada and other countries, aged 8 and older. The names of the columns give part and number of the question. Dates of the visit and of diagnosis and the test scores are not kept.
# Item text: not shipped -- PedsQL Multidimensional Fatigue Scale, no grant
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sultan_2023_leukaemia_fatigue")
FILES = {
    'data.sav': ('https://borealisdata.ca/api/access/datafile/475200?format=original',
        'ddcd1c8201b73f3ccd34f3249f05a6b254829b7760adc2d1e868ef30016d8676'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 285
    d["id"] = range(1, 286)
    d["cov_age"] = d["Age"]
    d["cov_sex_code"] = d["Sex"].astype("Int64")
    write("sultan_2023_pedsql_fatigue", d, [f"PedsQL_{p}{i}" for p in ("FG", "FSR", "FC") for i in range(1, 7)], [0, 1, 2, 3, 4], ["cov_age", "cov_sex_code"])


if __name__ == "__main__":
    main()
