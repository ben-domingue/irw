#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.v6wwpzgw5
# DOI: 10.5061/dryad.v6wwpzgw5
# Kim, S. H., Lee, B. G., & Choe, Y. H. (2021). Psychometric evaluation of patient assessment of chronic illness care among Korean cancer survivors [Data set]. Dryad. https://doi.org/10.5061/dryad.v6wwpzgw5
# Data: data.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: sheet README of the data file
# 204 cancer survivors at a university hospital in South Korea.
# Item text: not shipped -- published scales (PACIC, SF-36, General Self-Efficacy Scale, cancer survivor self-efficacy scale); the file has item numbers only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kim_2021_cancer_survivor_care")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/5048373/files/2021_PACIC_0620_(with_README).xlsx/content',
        'fbc87fb5a1f0d61f5a9c8e739f0f476e1818855a49bc6e50c4840cd90fd545a6'),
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
    d = pd.read_excel(raw("data.xlsx"), sheet_name="PACIC_validation_0620")
    assert len(d) == 204
    d["id"] = range(1, 205)
    d["cov_ecog"] = d["ECOG"].astype("Int64")
    q = lambda p, n: [f"{p}{i}" for i in range(1, n + 1)]
    write("kim_2021_cancer_pacic", d, q("PACIC", 20), [1, 2, 3, 4, 5], ["cov_ecog"])
    write("kim_2021_cancer_sf36", d, q("SF", 36), [1, 2, 3, 4, 5, 6], ["cov_ecog"])
    write("kim_2021_cancer_gse", d, q("SE", 10), [1, 2, 3, 4], ["cov_ecog"])
    write("kim_2021_cancer_csses", d, q("CSSES", 11), list(range(1, 11)), ["cov_ecog"])


if __name__ == "__main__":
    main()
