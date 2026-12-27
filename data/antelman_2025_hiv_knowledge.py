#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.cnp5hqc5n
# DOI: 10.5061/dryad.cnp5hqc5n
# Antelman, G. (2025). Adolescent clubs and self-efficacy linked to better HIV outcomes [Data set]. Dryad. https://doi.org/10.5061/dryad.cnp5hqc5n
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: datadictionary.csv of the deposit
# 154 interviewed adolescents of 645 patients with HIV in Tanzania. 1 correct, 0 incorrect. Summary scores of the other scales are not used.
# Item text: shipped (short wording of the data dictionary)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "antelman_2025_hiv_knowledge")
FILES = {
    'data.csv': ('https://datadryad.org/api/v2/files/4003471/download',
        'a5579c8b34fd9d1a4bf695beaca2042c50246a5a3c965687dc434e29d281fd59'),
}


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 645
    d["id"] = range(1, 646)
    d["cov_sex_code"] = d["sex"].astype("Int64")
    write("antelman_2025_hiv_knowledge", d, ["i_know_u_u", "i_know_cd4", "i_know_pmtct", "i_know_bf", "i_know_hivaids"], [0, 1], ["cov_sex_code"])


if __name__ == "__main__":
    main()
