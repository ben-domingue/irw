#!/usr/bin/env python3
# Source: https://zenodo.org/records/20855
# DOI: 10.5281/zenodo.20855
# Zambrano-Vargas, A. S. (2011). Cohesión, adaptabilidad familiar y el rendimiento académico en comunicación de alumnos de una institución educativa del Callao [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20855
# Data: data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 150 school students in Callao, Peru. Odd items are cohesion and even items adaptability. The totals and the marks in communication are not used.
# Item text: not shipped -- no variable or value labels for the items; FACES, a published scale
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zambrano_2011_faces")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/20855/files/2011_Zambrano_Cohesion_adaptabilidad_familiar_y_rendimiento_academico_en_comunicacion_de_alumnos_de_una_institucion_educativa_del_Callao.sav/content',
        '8e5a70f412a8723f58418f48e49589700099051a2bbbdd8270481d1b7d14d0bd'),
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
    d = pd.read_spss(raw("data.sav"), convert_categoricals=False)
    assert len(d) == 150
    d["id"] = range(1, 151)
    d["cov_age"], d["cov_sex"], d["cov_grade"] = d["EDAD"], d["SEXO"], d["GRADO"]
    write("zambrano_2011_faces", d, {f"ÍTEM{i}": f"ITEM{i}" for i in range(1, 21)}, [1, 2, 3, 4, 5], ["cov_age", "cov_sex", "cov_grade"])


if __name__ == "__main__":
    main()
