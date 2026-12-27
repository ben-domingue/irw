#!/usr/bin/env python3
# Source: https://osf.io/jndga
# DOI: 10.1371/journal.pone.0271356 (paper; the OSF project osf.io/jndga has no DOI)
# Moreno-Bella, E., Kulich, C., Willis, G. B., & Moya, M. (2019). What about diversity? The Effect of Organizational Economic Inequality on Perceived Presence of Women and Ethnic of Minority Groups Presence [Data set]. OSF. https://osf.io/jndga
# Data: study_1.sav, study_2.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: labels in the files
# Three experiments: people read about an organization with higher, lower or no economic inequality (cov_inequality) and judge it. The six attitude questions of study 2 (ATO_1 to ATO_6) carry the names of the same questions in study 1b. diversity_2 runs from white majority (1) to ethnic minority (7) in study 1 and the other way in study 2, so the two studies are separate tables.
# Item text: shipped from the SPSS labels, except diversity_climate (items of the Campbell Organizational Survey, no located grant).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "morenobella_2019_org_diversity")
FILES = {
    'study_1.sav': ('https://osf.io/download/d4j5t/',
        '1468100eb6eb70e2fa7739e8a6660f8071c6a57cc41e49f449dee70e65a47f91'),
    'study_2.sav': ('https://osf.io/download/5eynf/',
        'e6dedfbe080584d599b2f651db362bd993185ed492f17b8f1e9d39cce0dc4a6f'),
}

def sav(name):
    """(frame, metadata) of an SPSS file."""
    return pyreadstat.read_sav(raw(name))


def lab(d, m, c):
    """Text of the value labels of column c."""
    return d[c].map({k: v.strip().lower() for k, v in m.variable_value_labels[c].items()})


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
    a, m = sav("study_1.sav")
    b, n = sav("study_2.sav")
    b = b[b["E_end"] == 1].copy()
    for d, x in ((a, m), (b, n)):
        d["cov_age"] = d["age"].where(d["age"] >= 18)
        d["cov_gender"] = lab(d, x, "gender")
    a["cov_inequality"] = lab(a, m, "EI").str.replace(" inequality", "")
    b["cov_inequality"] = b["EI"].map({1: "higher", 2: "lower", 3: "equality"})
    a["cov_study"] = a["Base"].map({1: "1a", 2: "1b"})
    b["cov_study"] = "2"
    a["id"] = [f"1_{i}" for i in range(1, len(a) + 1)]
    b["id"] = [f"2_{i}" for i in range(1, len(b) + 1)]
    b = b.rename(columns={"ATO_1": "opport1", "ATO_2": "opport2", "ATO_3": "desire", "ATO_4": "work", "ATO_5": "invest", "ATO_6": "dure"})
    covs = ["cov_study", "cov_age", "cov_gender", "cov_inequality"]
    div, r = [f"diversity_{i}" for i in range(1, 5)], list(range(1, 8))
    write("morenobella_2019_diversity_study1", a, div, r, covs)
    write("morenobella_2019_diversity_study2", b, div, r, covs[1:])
    x = pd.concat([a[a["Base"] == 2], b], ignore_index=True)
    write("morenobella_2019_org_attitudes", x, ["desire", "opport1", "opport2", "work", "invest", "dure"], r, covs)
    write("morenobella_2019_diversity_climate", b, [f"COS_{i}" for i in range(1, 6)], r, covs[1:])
    write("morenobella_2019_minority_feeling", b, [f"Min_{i}" for i in range(1, 4)], r, covs[1:])


if __name__ == "__main__":
    main()
