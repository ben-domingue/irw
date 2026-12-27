#!/usr/bin/env python3
# Source: https://zenodo.org/records/22211845
# DOI: 10.5281/zenodo.22211845
# Buckle, G. (2026). Dataset on the Determinants of Generative AI Adoption and Use Among University Students in Ghana: A UTAUT-Based Survey [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22211845
# Data: Generative_AI_Adoption_and_Use_Among_University_Students_in_Ghana_A_UTAUT-Based_Survey.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5.
# 1 later row that repeats the whole of an earlier row is dropped.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "buckle_2026_genai")
FILES = {
    'Generative_AI_Adoption_and_Use_Among_University_Students_in_Ghana_A_UTAUT-Based_Survey.csv': ('https://zenodo.org/api/records/22211845/files/Dataset%20on%20the%20Determinants%20of%20Generative%20AI%20Adoption%20and%20Use%20Among%20University%20Students%20in%20Ghana:%20A%20UTAUT-Based%20Survey.csv/content',
        'd8d7cb9eee4b38e97eaba29cfbc768d25a7cea18234443da95a9eb2320bbcdf8'),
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
    d = pd.read_csv(raw('Generative_AI_Adoption_and_Use_Among_University_Students_in_Ghana_A_UTAUT-Based_Survey.csv'))
    assert len(d) == 801
    items = sorted(set([f"PE_{i}" for i in range(1, 8)]) | set([f"EE_{i}" for i in range(1, 6)]) | set([f"FC_{i}" for i in range(1, 4)]) | set([f"SI_{i}" for i in range(1, 6)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 800
    d["id"] = range(1, 801)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_gender"] = d["Gender"]
    d["cov_study_level"] = d["Year/Level of study"]
    covs = ['cov_age', 'cov_gender', 'cov_study_level']
    write("buckle_2026_genai_pe", d, [f"PE_{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("buckle_2026_genai_ee", d, [f"EE_{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("buckle_2026_genai_fc", d, [f"FC_{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("buckle_2026_genai_si", d, [f"SI_{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
