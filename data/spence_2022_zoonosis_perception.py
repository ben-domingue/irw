#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.dncjsxm32
# DOI: 10.5061/dryad.dncjsxm32
# Spence, C., Jenkins, S., & Osman, M. (2022). Impact of disease characteristics and knowledge on public risk perception of Zoonoses [Data set]. Dryad. https://doi.org/10.5061/dryad.dncjsxm32
# Data: data.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit (covariates and missing code)
# 727 adults in England rated 11 zoonoses on 12 characteristics. An item is the characteristic and the disease of the column heading, for example fear_lepto. -99 is missing. The README gives code 4 of ethnicity to both Mixed and Other, so ethnicity is not carried.
# Item text: not shipped -- the deposit has short names of the characteristics only; the wording is in the paper (10.1098/rsbl.2022.0148)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "spence_2022_zoonosis_perception")
FILES = {
    'data.xlsx': ('https://datadryad.org/api/v2/files/1689671/download',
        '9620811b68ced88cd5ee49007369fe43b9d4187c1613b186fe0528070d800893'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 727
    d["id"] = range(1, 728)
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female", 3: "other"})
    d["cov_age"] = d["age"].map({1: "18-24", 2: "25-34", 3: "35-44", 4: "45-54", 5: "55 and older"})
    items = [c for c in d.columns if re.fullmatch(r"(volun|known|sci|fami|act|nature|old|harm|fear|capa|reg|risk)_[a-z]+", str(c))]
    assert len(items) == 132
    write("spence_2022_zoonosis_perception", d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_gender", "cov_age"])


if __name__ == "__main__":
    main()
