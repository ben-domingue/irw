#!/usr/bin/env python3
# Source: https://zenodo.org/records/22658
# DOI: 10.5281/zenodo.22658
# Soto-Carrillo, R. G., & Valdivia-Escobedo, N. R. (2015). Niveles del síndrome de Burnout en profesoras de educación inicial sector Callao [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22658
# Data: data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 153 women teaching in nursery schools in Callao, Peru. One typing error (i19 61) is dropped. School names, stored as labels of a code, are not carried over.
# Item text: not shipped -- the file has item codes only (Maslach Burnout Inventory)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "soto_2015_teacher_mbi")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/22658/files/2012_SotoValdivia_Niveles_del_sindrome_de_burnout_en_profesoras_de_educacion_inicial_-_sector_Callao.sav/content',
        'f5dd862cb2a38b8cad63822ba90d69ba5d0d9a1d635834f8f6eb65312c6844ba'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 153
    d["id"] = range(1, 154)
    d["cov_age"] = d["edad"]
    d["cov_years_service"] = d["t.servicio"]
    d["cov_marital"] = d["casada"].map({1: "married", 2: "single"})
    write("soto_2015_teacher_mbi", d, [f"i{i}" for i in range(1, 23)], [0, 1, 2, 3, 4, 5, 6], ["cov_age", "cov_years_service", "cov_marital"])


if __name__ == "__main__":
    main()
