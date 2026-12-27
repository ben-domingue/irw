#!/usr/bin/env python3
# Source: https://zenodo.org/records/19711940
# DOI: 10.5281/zenodo.19711940
# Pérez-Ortiz, A., Sánchez-Medina, R., Rodriguez-Pérez, V., Becerra Gálvez, A. L., & Rosales-Piña, C. R. (2026). Dataset on HIV knowledge, treatment Adherence, self-stigma, quality of life, and subjective well-being in Mexican men living with HIV [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19711940
# Data: Base_de_datos_07.01.26.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 217 men. Self-stigma: 1 totally agree to 5 totally disagree. Adherence: 1 never to 5 always. Happiness: 1 disagree to 6 totally agree. Some items run the other way and are as given.
# The number before the dot in the variable name is the item code. The code 9 is no answer and is dropped.
# Not built: the knowledge questions (true, false, don't know; no key) and the quality of life questions (five pairs of neighbouring rows with different ages hold the same 35 answers). Open answers are dropped.
# Item text: not shipped -- the SPSS variable labels hold the Spanish wording; adherence looks like the ARMS scale, and the source of the stigma and happiness scales was not found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "perezortiz_2026_hiv")
FILES = {
    'Base_de_datos_07.01.26.sav': ('https://zenodo.org/api/records/19711940/files/Base%20de%20datos%2007.01.26.sav/content',
        '1964e68747dc642a21a32af190e850ad19c8e478209fb89809ff9e2fc83705e8'),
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
    d, _ = pyreadstat.read_sav(raw('Base_de_datos_07.01.26.sav'), encoding="latin1")
    d.columns = [c.split(".")[0] if c[0] in "CDE" else c for c in d.columns]
    assert len(d) == 217
    d["id"] = range(1, 218)
    d["cov_age"] = d["A4.Edad"]
    covs = ["cov_age"]
    write("perezortiz_2026_hiv_self_stigma", d, [f"C{i}" for i in range(1, 25)], [1, 2, 3, 4, 5], covs)
    write("perezortiz_2026_hiv_adherence", d, [f"D{i}" for i in range(1, 13)], [1, 2, 3, 4, 5], covs)
    write("perezortiz_2026_hiv_happiness", d, [f"E{i}" for i in range(1, 9)], [1, 2, 3, 4, 5, 6], covs)


if __name__ == "__main__":
    main()
