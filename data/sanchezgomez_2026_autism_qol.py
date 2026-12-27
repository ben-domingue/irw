#!/usr/bin/env python3
# Source: https://zenodo.org/records/18252900
# DOI: 10.5281/zenodo.18252900
# Sánchez-Gómez, V., Zenteno-Osorio, S., López-Cruz, M. A., Amor González, A. M., & Verdugo Alonso, M. Á. (2026). Measuring the quality of life of students with autism in Chilean general education schools [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18252900
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Codebook CL.csv of the deposit
# Teachers and other professionals in Chile rated 242 students with autism on 96 items in eight domains. Items ending in _rev in the source were reversed there and are returned to the answer given; the suffix is dropped. Codes of informant and student, country of birth and the skills ratings are not used.
# Item text: not shipped -- a published scale of quality of life of students with autism (KidsLife family), no grant found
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sanchezgomez_2026_autism_qol")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/18252900/files/Dataset%20CL.csv/content',
        'd179983bb0d6e7d8c3975b5289fab9fcce018c6ed23bda64d5184f24625107de'),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python", encoding="utf-8-sig")
    assert len(d) == 242
    d.columns = [c.strip() for c in d.columns]
    d["id"] = range(1, 243)
    for a, b in (("age", "Student_age"), ("grade", "Student_grade"), ("public_school", "public_school"), ("informant_experience_years", "Informant_experience_years")):
        d["cov_" + a] = pd.to_numeric(d[b], errors="coerce")
    d["cov_gender"] = d["Student_Gender"]
    d["cov_support_needs"] = d["Support_needs_level"].where(d["Support_needs_level"] < 90)
    covs = ["cov_age", "cov_gender", "cov_grade", "cov_public_school", "cov_support_needs", "cov_informant_experience_years"]
    cols = [c for c in d.columns if re.fullmatch(r"(mw|pw|ew|pd|sd|ir|si|ri)\d+(_rev)?", c)]
    assert len(cols) == 96
    items = {c: c.replace("_rev", "") for c in cols}
    write("sanchezgomez_2026_autism_qol", d, items, [1, 2, 3, 4], covs, undo=[v for k, v in items.items() if k.endswith("_rev")], top=5)


if __name__ == "__main__":
    main()
