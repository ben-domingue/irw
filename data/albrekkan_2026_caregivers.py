#!/usr/bin/env python3
# Source: https://zenodo.org/records/20643370
# DOI: 10.5281/zenodo.20643370
# Albrekkan, F., Alenezi, S., Ghesheyan, A., Almousa, M. S., Alabduljabbar, M. A., Alkanhal, I. M., Alzuhair, M. A., & Alahmadi, I. E. (2026). Caregiver burden and its association with depression, anxiety, and quality of life among caregivers of individuals with severe persistent mental illness in Saudi Arabia: A cross-sectional study. PLOS ONE, 21(8), e0355872. https://doi.org/10.1371/journal.pone.0355872
# Data: SPSS_Data_File_dr_fatima_ZBI_Study_caregivers.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# City is not used.
# Item text: not shipped -- published questionnaires; the file has item numbers only, and the Arabic versions are not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "albrekkan_2026_caregivers")
FILES = {
    'SPSS_Data_File_dr_fatima_ZBI_Study_caregivers.sav': ('https://zenodo.org/api/records/20643370/files/SPSS%20Data%20File_dr%20fatima_ZBI%20Study%20caregivers.sav/content',
        'd913f9b62a81ef56981f4660bc74532226fdea51a5628abc4ae79f0f3f6e3732'),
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


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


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
    d = pd.read_spss(raw('SPSS_Data_File_dr_fatima_ZBI_Study_caregivers.sav'), convert_categoricals=False)
    assert len(d) == 120
    d["id"] = range(1, 121)
    d["cov_sex"] = d["Sex"].map({0: "female", 1: "male"})
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    covs = ['cov_sex', 'cov_age']
    write("albrekkan_2026_caregivers_zarit", d, [f"ZBI_{i:02d}" for i in range(1, 13)], list(range(0, 5)), covs)
    write("albrekkan_2026_caregivers_whoqol", d, [f"QoL_{i:02d}" for i in range(1, 27)], list(range(1, 6)), covs)
    write("albrekkan_2026_caregivers_gad7", d, [f"GAD_{i:02d}" for i in range(1, 8)], list(range(0, 4)), covs)
    write("albrekkan_2026_caregivers_phq9", d, [f"PHQ_{i:02d}" for i in range(1, 10)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
