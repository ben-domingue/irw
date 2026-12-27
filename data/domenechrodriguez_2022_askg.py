#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/QUXA3
# DOI: 10.17605/OSF.IO/QUXA3 (paper 10.1371/journal.pone.0274505)
# Rodriguez, M. M. D., Patterson, C., Reveles, A. K., Litson, K., & Vazquez, A. (2022). ASK-G Data & Analysis Files [Data set]. OSF. https://doi.org/10.17605/OSF.IO/QUXA3
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels in the file
# Development data of the Awareness, Skills, and Knowledge - General scale (ASK-G). The columns Q7_1.0 to Q7_16.0 are a second question 7. Reversed copies and totals are not used. The file has no demographic columns.
# Item text: shipped for the study-authored item pool and group ratings from the labels; the published scales are held (see itemtext_provenance.csv).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "domenechrodriguez_2022_askg")
FILES = {
    'data.sav': ('https://osf.io/download/j2enf/',
        'b28832a14a283183d6db4ba8a370363743266565ae9d0cc6ef55df3afb6e8e60'),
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
    d, m = pyreadstat.read_sav(raw("data.sav"))
    d["id"] = range(1, len(d) + 1)
    r = lambda n: list(range(1, n + 1))
    pick = lambda p, n, s="": {f"{p}_{i}{s}": f"{p}_{i}{s}" for i in range(1, n + 1)}
    write("domenechrodriguez_2022_askg_pool", d, pick("Q33", 84), r(6), [])
    write("domenechrodriguez_2022_cobras", d, pick("Q3", 20), r(6), [])
    write("domenechrodriguez_2022_group_discrim", d, pick("Q5", 16), r(5), [])
    write("domenechrodriguez_2022_group_feelings", d, pick("Q7", 16), r(5), [])
    write("domenechrodriguez_2022_ethnocult_empathy", d, pick("Q9", 31), r(6), [])
    write("domenechrodriguez_2022_sdo", d, pick("Q7", 16, ".0"), r(7), [])
    write("domenechrodriguez_2022_bfi44", d, pick("Q8", 44), r(5), [])


if __name__ == "__main__":
    main()
