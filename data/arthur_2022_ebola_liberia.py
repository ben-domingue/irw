#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.h44j0zpmv
# DOI: 10.5061/dryad.h44j0zpmv
# Arthur, R. (2022). Community trust of government and non-governmental organizations during the 2014-16 Ebola epidemic in Liberia - survey responses [Data set]. Dryad. https://doi.org/10.5061/dryad.h44j0zpmv
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit
# 1,433 adults in three towns of Liberia. The respondent numbers repeat across towns, so id is the row. Social capital: 0 knows nobody, 1 an acquaintance, 2 a friend, 3 a family member; social30 is empty. True/false statements: 1 yes, 0 no. Trust: 1 completely trust to 5 completely distrust; 6 and 888 are missing.
# Item text: shipped for the statements on Ebola and the sources of information (README); the README lists neither the social capital questions nor the five periods of the last trust block
# PII: none in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "arthur_2022_ebola_liberia")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/5823549/files/data_clean.csv/content',
        '43d8333b58ab43917b34f815ebda78fb4dfb5f2294f0eab70372872a0fa72d10'),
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
    d = pd.read_csv(raw("data.csv"), encoding="latin1", low_memory=False)
    assert len(d) == 1433
    d["id"] = range(1, 1434)
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce").astype("Int64")
    d["cov_region"] = d["Region"].map({1: "Duazon", 2: "Careysburg", 3: "Tubmanburg"})
    d["cov_education_code"] = d["education"].astype("Int64")
    covs = ["cov_age", "cov_region", "cov_education_code"]
    write("arthur_2022_ebola_social_capital", d, [f"social{i}" for i in range(1, 35) if i != 30], [0, 1, 2, 3], covs)
    write("arthur_2022_ebola_knowledge", d, [f"TF{i}" for i in range(1, 7)], [0, 1], covs)
    write("arthur_2022_ebola_trust_sources", d, [f"trust_source{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], covs)
    write("arthur_2022_ebola_trust_periods", d, [f"trust{w}_{i}" for w in ("gov", "ngo") for i in range(1, 6)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
