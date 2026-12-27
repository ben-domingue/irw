#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/MZYHG
# DOI: 10.17605/OSF.IO/MZYHG
# Oliveira, S., Maçarico, T., Pacheco, R., Janeiro, I., & Marques-Pinto, A. (2025). Dataset of the paper "Mind the (Social and Emotional Competence) Gap to Support Higher Education Students' Well-Being: Psychometric Properties of the SECAB-A(S)" [Data set]. OSF. https://doi.org/10.17605/OSF.IO/MZYHG
# Data: data.sav, validity.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: labels in the files (no item wording)
# The three sleepiness items (KSSS) are not used: they correlate at .96. The second file has the well-being questionnaires of the part of the sample that answered them; ids do not link the two files. The answers of the Mental Health Continuum are stored 1 to 6. Nationality and the reversed copies are not used.
# Item text: not shipped -- the labels do not have the wording.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "oliveira_2025_student_competence")
FILES = {
    'data.sav': ('https://osf.io/download/de3ng/',
        'dc943c05aa38b52e59f00dceddcda9c785dc7b64421e5a89f98b8111cfc17487'),
    'validity.sav': ('https://osf.io/download/t5wef/',
        '8492710c80f89c7d421b88b872c385333ab7d1d645c9fed4b489775462bc8589'),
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
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].map({1: "female", 2: "male", 3: "non-binary"})
    covs = ["cov_age", "cov_gender"]
    items = [f"INTRA{i:02d}" for i in range(1, 16)] + [f"INTER{i:02d}" for i in range(1, 17)] + [f"TDR{i:02d}" for i in range(1, 7)]
    items = [c for c in items if c in d]
    assert len(items) == 37, items
    write("oliveira_2025_secab", d, items, list(range(1, 11)), covs)
    v, m = sav("validity.sav")
    v["id"] = range(1, len(v) + 1)
    v["cov_age"] = v["age"]
    v["cov_gender"] = v["gender"].map({1: "female", 2: "male", 3: "non-binary"})
    write("oliveira_2025_mhc_sf", v, [f"MHC{i:02d}" for i in range(1, 15)], [1, 2, 3, 4, 5, 6], covs)
    write("oliveira_2025_uwes", v, [f"UWES{i:02d}" for i in range(1, 10)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
