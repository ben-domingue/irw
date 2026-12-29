#!/usr/bin/env python3
# Source: https://doi.org/10.34894/IQD8MT
# DOI: 10.34894/IQD8MT
# van der Loo, J., Krahmer, E., & van Amelsvoort, M. (2019). Reflection in Learning to Write an Academic Text How does reflection affect observational learning and learning-by-doing in a research synthesis task? [dataset] [Data set]. DataverseNL. https://doi.org/10.34894/IQD8MT
# Data: data.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: none
# First-year university students in the Netherlands in a writing course experiment. Writing Style Questionnaire (planning 13, revision 12, filler 12; 1-7; 157 people) and writing self-efficacy (10 items, 0-100; 150 people).
# The five satisfaction questions are left out: 93 people answered. Rows that share a participant number are left out.
# Item text: not shipped; the variable labels are positional.
# PII: the participant number is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vanderloo_2019_writing")
FILES = {
    "data.sav": ("https://dataverse.nl/api/access/datafile/13802?format=original",
        "738c061f43ae98cd94a18c5b827d1dea5c62519e475dc80aa6a3efe47ce72f92"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_spss(raw("data.sav"), convert_categoricals=False)
    d["id"] = range(1, len(d) + 1)
    ppn = next(c for c in d.columns if c.lower().startswith("ppn"))
    d = d[~d[ppn].duplicated(keep=False) | d[ppn].isna()].copy()
    d["cov_method"] = d["Cond_instructional_method"]
    covs = ["cov_method"]
    wsq = [f"WSQ_{k}{i}" for k, n in (("PLAN", 13), ("REV", 12), ("FIL", 12)) for i in range(1, n + 1)]
    write("vanderloo_2019_writing_style", d, wsq, [1, 2, 3, 4, 5, 6, 7], covs)
    write("vanderloo_2019_self_efficacy", d, [f"self_{i}" for i in range(1, 11)], list(range(101)), covs)


if __name__ == "__main__":
    main()
