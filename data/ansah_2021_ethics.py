#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/SXMGU
# DOI: 10.17605/OSF.IO/SXMGU (paper 10.1371/journal.pone.0263557)
# Ansah, E. W., Asare, P., & Sambah, F. (2021). Ethics in healthcare: Knowledge, attitude and practices of nurses in the Cape Coast Metropolis of Ghana [Data set]. OSF. https://doi.org/10.17605/OSF.IO/SXMGU
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels in the file
# In attitude 1 is strongly agree and 4 strongly disagree. In knowledge 1 is a correct answer. In information_sources and barriers 1 is no and 2 is yes.
# Item text: shipped (SPSS variable and value labels).
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ansah_2021_ethics")
FILES = {
    'data.sav': ('https://osf.io/download/wp2um/',
        'cde38ef59648e24e7896348738a0fa2a7048a54789bff5b3a011a0b6cfa25ff9'),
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
    d, m = sav("data.sav")
    d["id"] = range(1, len(d) + 1)
    by = {c.lower(): c for c in d.columns}
    for k, n in (("b1", "sex"), ("b2", "age"), ("b3", "academic_qualification"), ("b4", "professional_qualification"), ("b5", "rank"), ("b6", "experience")):
        c = next(v for u, v in by.items() if re.match(k + r"(?!\d)", u) and not u.startswith("b30"))
        d["cov_" + n] = lab(d, m, c) if c in m.variable_value_labels else d[c]
    covs = ["cov_" + n for n in ("sex", "age", "academic_qualification", "professional_qualification", "rank", "experience")]
    pick = lambda p: [c for c in d.columns if re.match(p, c, re.I)]
    for table, p, n, r in (("knowledge", r"k(7|8|9|1[0-6])(?!\d)", 10, [0, 1]), ("attitude", r"a(1[7-9]|2[0-2])(?!\d)", 6, [1, 2, 3, 4]), ("practice", r"p2[3-8](?!\d)", 6, [1, 2, 3, 4]), ("information_sources", r"s29[a-f]", 6, [1, 2]), ("barriers", r"b30[a-j]", 10, [1, 2])):
        items = pick(p)
        assert len(items) == n, (table, items)
        write("ansah_2021_ethics_" + table, d, items, r, covs)


if __name__ == "__main__":
    main()
