#!/usr/bin/env python3
# Source: https://zenodo.org/records/20534497
# DOI: 10.5281/zenodo.20534497
# Vasquez-Velasquez, C. (2026). Percepción de la inteligencia artificial en la educación superior: estudio de enfoque mixto en estudiantes de universidades privadas de Lima Metropolitana [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20534497
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheets Libreria and Instrumento of the data file
# 221 students of private universities in Lima. Items have five steps, but the answer words differ by item (sheet Libreria).
# Item text: shipped (sheets Instrumento and Libreria; Spanish, English by IRW)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vasquez_velasquez_2026_ai_perception")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/20534497/files/dataset%20IA.xlsx/content',
        'aecee6c11c8d08e37f028a6df470cf424c4a4423015040ab4a233af9adc1f47d'),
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
    d = pd.read_excel(raw("data.xlsx"))
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 221
    d["id"] = range(1, 222)
    d["cov_age_group"] = d["edad"].map({0: "17-19", 1: "20-25", 2: "26-31", 3: "32-37", 4: "38 or more"})
    d["cov_sex"] = d["sexo"].map({0: "female", 1: "male"})
    d["cov_field"] = d["carrera"].map({0: "business", 1: "engineering", 2: "health", 3: "other"})
    write("vasquez_velasquez_2026_ai_perception", d, [f"V{i}" for i in range(1, 22)], [1, 2, 3, 4, 5], ["cov_age_group", "cov_sex", "cov_field"])


if __name__ == "__main__":
    main()
