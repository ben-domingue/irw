#!/usr/bin/env python3
# Source: https://zenodo.org/records/22867192
# DOI: 10.5281/zenodo.22867192
# Benitez Moreno, L. F. (2026). Base de datos: Alfabetización digital en salud (eHEALS) y autodiagnóstico odontológico en línea (n=172) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22867192
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording
# 172 patients of a university dental clinic in Medellín, Colombia. Item codes give the position in the block of eight. 1 is strongly disagree, 5 strongly agree as in the scale. The questions on self-diagnosis have single or nominal answers and are not used.
# Item text: not shipped -- eHEALS adapted to oral health, no grant; the Spanish wording is in the headings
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "benitezmoreno_2026_eheals_oral")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/22867192/files/Base_datos_eHEALS_autodiagnostico_n172.xlsx/content',
        '473880b1a34859597d746f44e8ca946ac6a2b0216f30b81e35065af357f1d90b'),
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
    assert len(d) == 172
    d["id"] = range(1, 173)
    items = {c: f"eheals{i}" for i, c in enumerate(d.columns[28:36], 1)}
    assert "encontrar informaci" in list(items)[0] and "seguro(a)" in list(items)[7]
    write("benitezmoreno_2026_eheals_oral", d, items, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
