#!/usr/bin/env python3
# Source: https://zenodo.org/records/18993680
# DOI: 10.5281/zenodo.18993680
# Tan, L. E., Sasmoko, Yossy, E. H., & Hermanus, D. R. (2026). A Data-Driven and Explainable AI Model for Human-Centric Artificial Intelligence Readiness Among Primary Teachers [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18993680
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording and the item code
# 235 primary school teachers in Jakarta, Banten and West Java. Item codes are those in the headings; where a heading lists several codes the first is used. The last two columns have the same heading (AIR1). The second is unrelated to every other item (no correlation above 0.13; 0.00 with the first) and is left out. City and school name are not carried over.
# Item text: shipped (headings; Indonesian, English by IRW)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tan_2026_ai_readiness")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/18993680/files/Data%20Teacher%20AIR%20in%20Elementary%20School%20235.xlsx/content',
        'e082ababad6b9797a65d8e579a965ded59b7022ac410df9e2b6150419c5febce'),
}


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
    d = pd.read_excel(raw("data.xlsx"), header=None)
    heads = [" ".join(str(c).split()) for c in d.iloc[9]]
    assert heads[0] == "R" and heads[72] == heads[73]
    d = d.iloc[10:].reset_index(drop=True)
    assert len(d) == 235
    d["id"] = range(1, 236)
    items = {}
    for i in range(10, 73):
        if heads[i] == "nan":
            continue
        code = re.match(r"[A-Z]+ ?\d[AB]?", heads[i])[0].replace(" ", "")
        items[i] = code
    assert len(set(items.values())) == len(items) == 63
    for i, name in ((2, "gender"), (3, "age_group"), (4, "experience"), (5, "certified"), (7, "school_type")):
        d["cov_" + name] = d[i].astype(str).str.strip().str.split(" / ").str[-1]
    d["cov_gender"] = d["cov_gender"].map({"Perempuan": "female", "Laki-laki": "male"})
    write("tan_2026_ai_readiness", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group", "cov_experience", "cov_certified", "cov_school_type"])


if __name__ == "__main__":
    main()
